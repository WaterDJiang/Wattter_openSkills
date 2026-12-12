import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { copyFileSync, lstatSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { homedir, tmpdir } from 'node:os'
import { isAbsolute, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const release = 'https://waterdjiang.github.io/geo-action-privacy/downloads/v0.3.3'
const windows = process.platform === 'win32'
const archive = windows ? 'geo-action-cli.zip' : 'geo-action-cli.tar.gz'
const expected = windows
  ? '4872204fb27d48088305b189e714d9a1d3baac7c5b4cfe60a9ca28eec27cd2ac'
  : 'e704c20d585314448b48def918fc7630244c1536d87c848d562630b211487fa4'
const skill = fileURLToPath(new URL('../', import.meta.url))
const files = ['SKILL.md', 'README.md', 'requirements.txt', 'agents/openai.yaml', 'scripts/install-bridge.mjs']

// The 0.3.3 installer replaces entire directories. Compare only known Skill files,
// and never follow links or read any extra files in a user's installation.
function signature(directory, relative = '', sourceRoot = false) {
  const hash = createHash('sha256')
  for (const name of readdirSync(directory).sort()) {
    const file = join(directory, name)
    const key = relative + name
    const info = lstatSync(file)
    // Claude Code tracks sessions in the downloaded plugin cache, never in the payload.
    if (sourceRoot && key === '.in_use' && info.isDirectory()) continue
    hash.update(key)
    if (info.isDirectory() && ['agents', 'scripts'].includes(key)) {
      hash.update(signature(file, key + '/'))
    } else if (info.isFile() && files.includes(key) && info.size <= 1024 * 1024) {
      hash.update(createHash('sha256').update(readFileSync(file)).digest())
    } else {
      throw new Error(`发现自定义内容或链接，已停止以保护同名 Skill：${file}`)
    }
  }
  return hash.digest('hex')
}

function stageSkill(payload) {
  const home = homedir()
  const data = windows
    ? join(process.env.LOCALAPPDATA, 'GeoAction')
    : process.platform === 'darwin'
      ? join(home, 'Library/Application Support/GEO Action')
      : join(process.env.XDG_DATA_HOME || join(home, '.local/share'), 'geo-action')
  const staged = join(payload, 'skills/geo-action')
  const known = [signature(skill, '', true), signature(staged)]
  for (const root of [join(home, '.codex'), join(home, '.claude'), data]) {
    const destination = join(root, 'skills/geo-action')
    const info = lstatSync(destination, { throwIfNoEntry: false })
    if (info && (!info.isDirectory() || !known.includes(signature(destination)))) {
      throw new Error(`发现不同的同名 Skill，已停止安装，请先核对：${destination}`)
    }
  }
  mkdirSync(join(staged, 'scripts'))
  for (const file of files) copyFileSync(join(skill, file), join(staged, file))
  return data
}

// Windows PowerShell 5.1 expects a BOM in Chinese scripts but adds it to
// Set-Content -Encoding UTF8 JSON too. The 0.3.3 host calls JSON.parse directly.
function prepareWindowsInstall(payload, data, extensionId) {
  const invalid = new Error('无法核对本次 Windows 安装信息，已停止，请检查扩展 ID 和本机安装目录。')
  const paths = ['config.json', 'cn.wattter.geo_action.json'].map((name) => join(data, name))
  const inspect = (file) => {
    const dir = lstatSync(data, { throwIfNoEntry: false })
    if (!isAbsolute(data) || (dir && !dir.isDirectory())) throw invalid
    const info = lstatSync(file, { throwIfNoEntry: false })
    if (info && (!info.isFile() || info.nlink !== 1 || info.size > 16 * 1024)) throw invalid
    return info?.mtimeMs
  }
  const previous = paths.map(inspect)
  const script = join(payload, 'native-host/install.ps1')
  const bom = Buffer.from([0xef, 0xbb, 0xbf])
  writeFileSync(script, Buffer.concat([bom, readFileSync(script)]))
  const start = Date.now()
  return () => {
    const records = paths.map((file, index) => {
      const modified = inspect(file)
      if (!modified || modified === previous[index] || modified < start - 1000) throw invalid
      const bytes = readFileSync(file)
      const content = bytes.subarray(0, 3).equals(bom) ? bytes.subarray(3) : bytes
      try {
        return { file, modified, content, hasBom: content !== bytes, value: JSON.parse(content.toString('utf8')) }
      } catch {
        throw invalid
      }
    })
    const [config, manifest] = records.map(({ value }) => value)
    const installed = Date.parse(config?.installedAt)
    if (config?.extensionId !== extensionId || config.version !== '0.3.3' || Object.keys(config).length !== 3 ||
        !Number.isFinite(installed) || installed < start - 1000 || installed > Date.now() + 1000 ||
        manifest?.name !== 'cn.wattter.geo_action' || manifest.type !== 'stdio' ||
        manifest.description !== 'GEO Action local AI and CLI bridge' || Object.keys(manifest).length !== 5 ||
        manifest.path !== join(data, 'GeoActionNativeHost.exe') ||
        !Array.isArray(manifest.allowed_origins) || manifest.allowed_origins.length !== 1 ||
        manifest.allowed_origins[0] !== `chrome-extension://${extensionId}/`) throw invalid
    for (const { file, modified, content, hasBom } of records) {
      if (inspect(file) !== modified) throw invalid
      if (hasBom) writeFileSync(file, content)
    }
  }
}

async function install(args) {
  if (args.length !== 3 || args[0] !== '--extension-id' || args[2] !== '--confirm') {
    throw new Error('需要用户明确同意。用法：node install-bridge.mjs --extension-id <扩展 ID> --confirm')
  }
  const extensionId = args[1]
  if (!/^[a-p]{32}$/.test(extensionId)) throw new Error('请从当前插件复制 32 位扩展 ID。')
  if (Number(process.versions.node.split('.')[0]) < 18) throw new Error('需要 Node.js 18 或更高版本。')
  if (!['darwin', 'linux', 'win32'].includes(process.platform) || process.env.GEO_ACTION_TEST_ROOT) {
    throw new Error('仅支持 macOS、Linux 和 Windows 的当前用户环境。')
  }
  const response = await fetch(`${release}/${archive}`, {
    redirect: 'error',
    signal: AbortSignal.timeout(30_000),
  })
  if (!response.ok) throw new Error(`CLI 下载失败，HTTP ${response.status}`)
  const bytes = Buffer.from(await response.arrayBuffer())
  if (createHash('sha256').update(bytes).digest('hex') !== expected) {
    throw new Error('CLI 0.3.3 安装包 SHA-256 校验失败，已停止安装。')
  }
  const temp = mkdtempSync(join(tmpdir(), 'geo-action-'))
  try {
    writeFileSync(join(temp, archive), bytes)
    const ps = ['-NoProfile', '-NonInteractive']
    if (windows) {
      execFileSync('powershell.exe', [...ps, '-Command', 'Expand-Archive -LiteralPath geo-action-cli.zip -DestinationPath .'], { cwd: temp })
    } else {
      execFileSync('tar', ['-xzf', archive], { cwd: temp })
    }
    const payload = join(temp, 'geo-action-cli')
    const data = stageSkill(payload)
    const verifyWindowsInstall = windows && prepareWindowsInstall(payload, data, extensionId)
    execFileSync(windows ? 'powershell.exe' : '/bin/sh', windows
      ? [...ps, '-File', 'native-host/install.ps1', '-ExtensionId', extensionId]
      : ['native-host/install.sh', '--extension-id', extensionId], {
      cwd: payload,
      env: { ...process.env, GEO_ACTION_PAYLOAD_DIR: payload },
      stdio: 'inherit',
    })
    if (verifyWindowsInstall) verifyWindowsInstall()
  } finally {
    rmSync(temp, { recursive: true, force: true })
  }
}

install(process.argv.slice(2)).catch((error) => {
  console.error(error.message)
  process.exitCode = 1
})
