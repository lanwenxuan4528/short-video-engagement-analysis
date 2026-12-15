# 短视频用户观看与互动行为分析

**Short Video User Engagement Analysis**

用快手 KuaiRand-Pure 随机曝光日志研究观看时长与点赞、评论、关注和转发的关系，以及视频在观看与互动两个指标上的分歧。项目以 MySQL 8.0 和 SQL 为核心，Python、Pandas 和 Matplotlib 负责审计、调度与可视化。汇总 CSV 可用 Excel 的「数据 → 自文本/CSV」导入。

![视频观看与互动四象限](reports/charts/quadrants.png)

[研究结果与产品启示](reports/analysis_report.md) · [数据字典](docs/data_dictionary.md) · [指标定义](docs/metric_definitions.md) · [研究方法](docs/methodology.md)

## 主要发现

- 在 1,186,059 条合格随机曝光中，正观看时长分箱的点赞率由最短段的 0.177% 逐步升至 60 秒及以上段的 3.005%。
- 每个视频至少有 100 条合格曝光时，高观看低互动有 1,710 个视频，低观看高互动有 1,727 个视频。两个指标能揭示不同的视频表现。

## 复现

在项目根目录打开 PowerShell。安装 Python 依赖，并将原始数据路径指向现有六个文件。MySQL 服务需开启 `local_infile`。可用有权限的账号在 Workbench 检查 `SHOW GLOBAL VARIABLES LIKE 'local_infile';`。若为 OFF，使用允许加载本地文件的独立实例，或由该服务器管理员按其配置流程开启。客户端限制可加载的目录为指定的原始数据目录。

```powershell
python -m pip install -r requirements.txt
$env:KUAIRAND_RAW_DIR = 'E:/mysqllearning/KuaiRand-Pure/data/raw'
$env:KUAIRAND_MYSQL_EXE = 'C:/Program Files/MySQL/MySQL Server 8.0/bin/mysql.exe'
$mysqlTools = Split-Path $env:KUAIRAND_MYSQL_EXE
& "$mysqlTools/mysql_config_editor.exe" set --login-path=kuairand --host=127.0.0.1 --user=YOUR_USER --password
$env:KUAIRAND_MYSQL_LOGIN_PATH = 'kuairand'
python python/data_import.py
python python/data_processing.py
python python/visualization.py
python python/render_report.py
```

首次运行需要对 `kuairand_analysis` 建库、建表、建视图及读写权限，另需创建临时表权限。后续运行会替换这个项目的分析快照。只审计原始文件时使用 `python python/data_import.py --audit-only`。也可通过已设置的 MySQL 登录路径或环境变量提供连接信息。项目脚本不会写入原始目录。

`sql/01–02` 初始化，`03–07` 按顺序在 `kuairand_analysis` 中执行。Workbench 用户可先选择该 schema 再运行查询。每个命名结果对应 `data/processed` 下的一份 CSV，导出保留计数、分母和输入清单。Git 默认忽略 CSV 和原始数据目录，项目可展示报告、图表与代码。

## 数据与许可

数据源为 Gao 等人在 CIKM 2022 发布的 KuaiRand。当前本地发布包自带 CC BY-SA 4.0，官方 Zenodo 记录标为 CC BY 4.0。本项目引用原始研究并保留数据署名，原始 CSV 由读者从其使用的发布渠道取得并遵循随包条款。 [官方 Zenodo 归档](https://zenodo.org/records/10439422) · [论文](https://doi.org/10.1145/3511808.3557624)
