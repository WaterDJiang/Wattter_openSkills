# 本地使用日志与长期经验

每次用本 Skill 制作、改稿或分段交付，都用同一个运行编号串起开工、暂停、退回、复验和本次收尾。技能维护仍在仓库的规格和测试记录中留档。使用日志由执行者操作，用户只需提出需求。

## 开工与续做

从本 Skill 安装目录执行下列命令。为新的委托生成唯一、无个人信息的运行编号。把编号留在已有简报或交付回执中。后续「接着做」「改刚才那段」查回该编号，新的委托另开。用途尽量用目录中稳定的用法，系列使用稳定的栏目代号。

```sh
python3 scripts/run_log.py recall --route 剧情解说 --series screen-notes
python3 scripts/run_log.py start --run cut-001 --route 剧情解说 --series screen-notes
python3 scripts/run_log.py record --run cut-001 --stage brief --status active --note '比较两次推门动作，说明人物为什么回头，本次交解说短片' --evidence 'brief-v1'
python3 scripts/run_log.py history --run cut-001
```

无栏目时省略 `--series`。检索命中的做法供本次对应工位参考，当前用户要求优先。经验文字没有代替用户授权的效力。写库失败时保留已有项目回执，说明未写入的阶段，恢复后用同一编号补记。

## 在交付或暂停前留什么

只记交付范围、重要退修和真实状态。完整素材、原话、版本证据留在项目里。日志用脱敏摘要及项目内的镜头号、时码、回执名定位。避免录入真实姓名、联系方式、私人绝对路径、完整剧本或录音。没有实际复核的事项继续标为待办。

```sh
python3 scripts/run_log.py record --run cut-001 --stage preview --status waiting --note '已交四帧，待本版确认' --evidence 'preview-v1'
python3 scripts/run_log.py record --run cut-001 --stage edit --status active --issue clue --resolution open --note '观众听见门响时还看不到是谁进来，需提前出现门口倒影' --evidence 'v1 shot-b 00:08'
python3 scripts/run_log.py record --run cut-001 --stage review --status active --issue clue --resolution fixed --note '同段复看，门响前能辨认倒影' --evidence 'v2 shot-b 00:07–00:09'
python3 scripts/run_log.py record --run cut-001 --stage delivery --status delivered --note '已交约定版本，采用意见待回' --evidence 'v2 delivery'
```

只交剧本时，检查最后一句和指定范围后可以直接登记剧本已交付。等用户时记 `waiting`，受外部条件阻塞记 `blocked`。登记阻断问题时沿用同一问题编号，程序检查问题都有复验记录后才接受 `delivered`。交付后用户回来改片，继续在原编号追加。重复提交命令可安全重试。另一次返修需要重复同一句描述时，用新的 `--event` 编号区别两次动作。交付、用户认可成片和用户同意跨片复用分别记录。

## 怎样把反馈留给下一次

本片错误和普通偏好先写当次日志。类似问题再次出现时，回看前后两次依据，判断能否复用，也可以按用户明确的长期要求直接提炼。写候选时给出触发条件与具体做法。只在用户明确采用后登记采用依据。同一期的多次转述按一次反馈处理。

```sh
python3 scripts/run_log.py candidate --run cut-001 --scope series --key show-clue --note '关系解说先让观众看到引起回应的线索，再切到反应'
python3 scripts/run_log.py recall --route 剧情解说 --series screen-notes --candidates
```

用户确认长期适用后，运行 `adopt --run 运行编号 --key 经验编号 --confirmation '本次明确采用的脱敏依据'`。用户撤销时用 `retire` 及相同定位参数记录原因。在上述命令前加 `python3 scripts/run_log.py`。选择最窄的适用范围，`series` 限同一用途下的同一栏目，`route` 限用途，`global` 用于用户明确提出的通用偏好。日常开工默认只召回已采用且适用的经验。

默认库在 `$XDG_STATE_HOME/wtt-code-video-studio/`，未设置时使用 `~/.local/state/wtt-code-video-studio/`。测试或不同客户需要隔离时，在子命令前传 `--store 私有目录`。此库留在用户设备，发布 Skill 时只分发工具和说明。
