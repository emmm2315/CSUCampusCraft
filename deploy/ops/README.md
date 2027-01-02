# 商城生产运维手册

[查看线上版本](https://craft.emmm2315.com/revision.txt) · [查看健康检查](https://github.com/emmm2315/CSUCampusCraft/actions/workflows/campus-health.yml) · [查看发布任务](https://github.com/emmm2315/CSUCampusCraft/actions/workflows/ci.yml)

## 平时怎么查

以下命令均在商城所在的 Linux 服务器执行。前四行只读，最后一行只预览镜像清理候选。

```bash
systemctl list-timers --all 'craft-*'
sudo /opt/campuscraft/ops/ops.py status
sudo journalctl -u craft-monitor.service -u craft-release.service -n 50 --no-pager
sudo journalctl -u craft-backup.service -u craft-restore.service -u craft-cleanup.service -n 60 --no-pager
sudo /opt/campuscraft/ops/ops.py cleanup
```

| 任务 | 北京时间或间隔 | 作用 |
| --- | --- | --- |
| craft-release | 结束后约 3 分钟 | 核对生产分支最新成功的推送，按需发布 |
| craft-backup | 每日 00、06、12、18 时的第 17 分钟，另在新版本启动前执行 | 加密数据库和项目配置，校验后保留 |
| craft-restore | 周日 04:37 | 在无外网的临时 PostgreSQL 实例中恢复最近一次备份 |
| craft-cleanup | 每日 04:07 | 清理未被使用的旧版商城镜像 |
| craft-monitor | 结束后约 2 分钟 | 写本机状态、短期历史及公网心跳 |

日历任务设置了最多 90 秒随机延迟，关机错过的任务开机后补跑。发布和清理共用排他锁。发布占锁时监控保留上次心跳，切换前也沿用原时间戳。

## 收到 GitHub Actions 失败通知后

默认分支上的 [campus-health.yml](../../.github/workflows/campus-health.yml) 每小时第 07、22、37、52 分钟计划执行，GitHub 可能延迟调度。它无需服务器密钥，检查 HTTPS、登录页面、版本标识、分类接口、会话验证配置及 [心跳](https://craft.emmm2315.com/craft-health.json)。失败后每隔 20 秒重试，合计 3 次。通知沿用个人的仓库和 Actions 设置。修复后可在 Actions 手动执行，目标分支选 main。

- 心跳超过 10 分钟，先看主机网络、商城代理、发布锁和 craft-monitor.timer。服务器离线时外部任务仍可检测。
- `database` 检查挂卷身份、查询和连接占用达到 85% 的情况。`https` 检查线上版本、登录页和分类接口。`standby` 检查备用槽的进程、标签与版本。
- `runtime` 检查活动应用与数据库内存工作集超过上限的 90%、重启次数增加、当前日志达到 100 MiB，或 API 最近 5 分钟的最多 2,000 条记录中至少 5 条 5xx。未设内存上限的容器只记录用量。上次状态文件损坏时会记录一次告警并用新采样重建。
- `disk` 检查项目、备份及 Docker 目录所在文件系统可用空间不超过 4 GiB、可用 inode 不超过 5 万、项目备份密文达到 1 GiB，或备份临时目录滞留超过 20 分钟。`backup` 检查最新备份完整性、密钥权限及 8 小时时限。`restore` 和 `cleanup` 的时限分别是 8 天和 2 天。发布暂停或等锁超过两分钟时，清理会跳过，保留上次真正成功的时间。
- `timers` 先查上述定时器、各项服务的 Result 和 deployment/paused。手动回滚后会暂停发布，需查明原因再恢复。
- 本机 status.json 的 faults 反映当前问题，journal 只在状态变化时记录 ALERT 和 RECOVERED。私有 history.jsonl 超过 4 MiB 轮换一次。若相邻采样间隔超过 10 分钟，恢复采样后报告一次 timers。
- GitHub 调度可能延迟数小时。公网心跳保留当前和待通知的故障码，last_failure 按类别记录本次故障首次发现时间。故障恢复后，监控只读查询[该工作流的公开运行记录](https://docs.github.com/en/rest/actions/workflow-runs#list-workflow-runs-for-a-workflow)，直到确认仓库所有者的 main 分支定时或手动检查在发现故障后启动且失败，才清除这类待通知记录。同类故障复发会重新计时。查询失败时保留待通知记录。正常期间不查询此接口，无需向服务器提供 GitHub 令牌。
- 收到告警时若本机 faults 已为空，先核对近期 RECOVERED 和 [GitHub 的失败记录](https://github.com/emmm2315/CSUCampusCraft/actions/workflows/campus-health.yml)。GitHub API 有缓存，等一到两次本地采样再复查。持续故障仍可能产生多次通知。工作流失败记录不能证明个人邮箱已收件。[定时调度限制](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)和[通知规则](https://docs.github.com/en/actions/concepts/workflows-and-actions/notifications-for-workflow-runs)由 GitHub 管理。

## 备份与恢复

```bash
sudo systemctl start craft-backup.service
sudo systemctl start craft-restore.service
sudo cat /opt/campuscraft/ops/restore.ok
sudo journalctl -u craft-restore.service -n 15 --no-pager
```

每份备份位于 `/var/backups/campuscraft/craft-<UTC 时间>/`。db.dump.gpg 包含 PostgreSQL 自定义归档，保留会话表结构并排除会话数据。config.tar.gpg 只包含 api.env、db.env、部署版本记录和发布脚本。两者均经 GnuPG AES-256 加密，校验清单为 SHA256SUMS。最近 7 天全留，超过 7 天至 30 天按 UTC 日期保留最新一份，总计至少保留最近两份。仅在新备份校验成功后清理，未知目录和额外文件不动。

恢复演练使用现有 PostgreSQL 17 Alpine 镜像，临时数据位于 220 MiB 的 tmpfs，容器限 0.5 核和 384 MiB 内存，不发布端口，不挂生产卷。容器内独立设置了 15 分钟超时，宿主脚本意外退出时仍可自行结束。演练核对管理员、约束、迁移记录、订单金额、会话排除及配置归档目录。数据增长后若空间不足，应先预估独立恢复环境所需容量。

发生事故时按以下顺序操作。

1. 记录故障时间和当前版本，保护现场，挑选故障前的备份。演练默认读取最新一份。恢复指定历史版本时应在另一套隔离环境工作。
2. 将选中目录的两个密文、SHA256SUMS 和单独保管的密钥送至隔离环境。以受限账号核验 `sha256sum -c SHA256SUMS`。密钥位于源机 `/opt/campuscraft/ops/backup.key`，权限 0600。不要把密钥、明文环境变量或备份放进仓库、公共制品和操作日志。
3. 在隔离环境准备空库和对应角色。参照 [backup.sh](backup.sh) 的 verify 分支，用 GnuPG 流式解密后交给 pg_restore 的单事务模式。单独检查配置归档，按需恢复到受限目录。核对业务表、订单金额、约束和版本后再安排切换。禁止将演练命令指向生产库。
4. 备份与密钥默认保存在同一主机，需另存到独立介质才能防止整机遗失。系统定时器不向外部存储上传数据。

## 发布和磁盘边界

- 发布只读取 `refactor/go-vue-postgres` 的成功推送。校验制品和镜像后必须成功完成备份，才替换备用槽并启动可能执行迁移的 API。校验公网失败会尝试切回原端口。手动执行 `sudo /opt/campuscraft/bin/release rollback` 会切回上一对镜像并暂停后续发布，数据库不会自动回退。确认兼容性、修复分支且准备继续发布后，才移除项目的 deployment/paused 文件。
- 只处理完整 SHA 标签、OCI 版本匹配的 campuscraft-api 与 campuscraft-web 镜像对。保护活动版本、回滚版本、最新三对及任何容器仍引用的镜像。备份异常、槽位异常或发布暂停时停止清理。不会清数据库卷、其他容器或全局构建缓存。确认预览后可执行 `sudo systemctl start craft-cleanup.service`。
- 新建的前后端容器各保留 3 个 10 MiB 日志文件。旧容器下次自然替换时生效。运行中的数据库只监控日志大小，避免为了改日志策略重建数据库。

## 运维脚本更新

依赖 Bash、Python 3.11+、Docker、systemd、cgroup v2 的 systemd 驱动、GnuPG、jq、curl、zstd、Caddy 和常用 Linux 工具。服务器现有的数据库、环境文件、两个槽位及其版本记录必须完整。脚本按当前部署布局编写。

管理员需独立审核和安装运维脚本。将 backup.sh、ops.py、retention.py 安装至 root 专用的 /opt/campuscraft/ops，保留现有 backup.key 和 gnupg 目录，备份目录权限 0700。将配套的 craft-*.service 与 craft-*.timer 放到 /etc/systemd/system 并重新加载单元。先手动验证备份和恢复，再启用对应 timer，最后在持有 sync.lock 时更新 /opt/campuscraft/bin/release。GitHub Release 仅交付应用镜像，不自动替换以 root 身份运行的脚本。

在仓库根目录用 `python3 -B deploy/ops/test_ops.py -v` 运行离线策略测试。它模拟故障，不向线上发送失败告警。
