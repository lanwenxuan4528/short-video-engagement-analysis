"""Write the report from verified MySQL result exports."""
import json

from data_import import OUT, RANDOM, ROOT
from visualization import BINS, read


def main():
    quality = read("quality").iloc[0]
    overview = read("overview").iloc[0]
    buckets = read("watch_buckets")
    videos = read("videos")
    cohort = videos[videos.n >= 100]
    quadrants = cohort.quadrant.value_counts()
    strata = read("duration_strata")
    audit = json.loads((OUT / "csv_audit.json").read_text(encoding="utf-8"))[RANDOM]
    if (buckets.n.sum() != overview.n or videos.n.sum() != overview.n
            or strata.n.sum() != overview.n):
        raise ValueError("Exposure counts disagree between SQL result sets.")
    version = read("database_version").mysql_version.iloc[0]
    user_hist = read("user_distribution")
    if user_hist.users.sum() != overview.users or (user_hist.users * user_hist.exposures).sum() != overview.n:
        raise ValueError("User histogram does not reconcile with the overview.")
    actions = ["likes", "comments", "follows", "forwards"]
    labels = ["点赞", "评论", "关注", "转发"]
    for field in actions:
        if buckets[field].sum() != overview[field] or strata[field].sum() != overview[field]:
            raise ValueError(f"Action totals disagree for {field}.")
    max_like = buckets.loc[(buckets.likes / buckets.n).idxmax()]
    positive = buckets[buckets.watch_bin > 0]
    increase = (positive.likes / positive.n).is_monotonic_increasing
    direction = "单调上升" if increase else "未呈单调上升"
    other_trends = "、".join(
        f"{label}率{'单调上升' if (positive[field] / positive.n).is_monotonic_increasing else '未呈单调上升'}"
        for field, label in zip(actions[1:], labels[1:])
    )
    high_low = quadrants.get("High watch / low action", 0)
    low_high = quadrants.get("Low watch / high action", 0)
    table = [
        "| 观看秒数 | 曝光 | 点赞 | 评论 | 关注 | 转发 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in buckets.itertuples():
        rates = " | ".join(f"{getattr(row, field):,} ({getattr(row, field)/row.n:.3%})"
                           for field in actions)
        table.append(f"| {BINS[row.watch_bin]} | {row.n:,} | {rates} |")
    overall = "、".join(f"{label} {int(overview[field]):,} 次（{overview[field]/overview.n:.3%}）"
                       for label, field in zip(labels, actions))
    quadrant_table = "\n".join(f"| {label} | {count:,} |" for label, count in quadrants.items())
    strata_table = "\n".join(
        f"| {row.duration_band.replace('<', '&lt;')} | {row.watch_band.replace('<', '&lt;')} | {row.n:,} | "
        f"{row.likes/row.n:.3%} | {row.action_n/row.n:.3%} |"
        for row in strata.itertuples()
    )
    text = f"""# 短视频用户观看与互动行为分析

## 业务问题与主要发现

观看时长能否反映用户兴趣，主动互动能否提供补充？在 KuaiRand-Pure 的随机曝光样本中，正观看时长分箱的点赞率{direction}。点赞率最高的是 {BINS[int(max_like.watch_bin)]} 秒段（{max_like.likes/max_like.n:.3%}，{int(max_like.n):,} 次曝光）。在达到样本门槛的视频中，高观看低互动与低观看高互动分别有 **{high_low:,}** 和 **{low_high:,}** 个视频。观看与互动可共同用于定位值得复查的视频。真实兴趣属于未观测变量。

## 数据来源与清洗

MySQL {version} 查询核对出 {int(quality.raw_n):,} 条发布记录，涉及 {int(quality.users):,} 个用户与 {int(quality.videos):,} 个视频。发布日期字段范围 {int(quality.first_date)} 至 {int(quality.last_date)}。CSV 全列空值数为 {sum(c["missing"] for c in audit["columns"].values()):,}。候选重复键额外记录 {int(quality.repeated_candidate_key):,} 条，全行重复额外记录 {audit["exact_duplicate_rows"]:,} 条，均保留以复现发布口径。

按随机标志、观看时长与四项标签筛选后，共 {int(overview.n):,} 条合格曝光。零观看 {int(quality.zero_play):,} 条，正片长且观看超片长 {int(quality.exceeds_duration):,} 条，均保留。非正片长 {int(quality.nonpositive_duration):,} 条在片长分层中归为未知，从截断观看比例的分母移除。每日统计使用发布日期。UTC+8 对照发现 {audit['random_checks']['date_mismatches_asia_shanghai']:,} 条日期差异，本研究避开小时指标。 [官方数据归档](https://zenodo.org/records/10439422)

## 指标与分析方法

以合格曝光为分母计算发生率，任一互动是点赞、评论、关注、转发的并集。观看秒数等于记录毫秒除以 1000。曝光级比较固定分箱和片长分层。视频级按至少 100 次曝光筛选，然后使用视频等权中位数划分四象限。 [指标定义](../docs/metric_definitions.md) · [研究方法](../docs/methodology.md)

## 用户分布与互动概览

每位用户平均有 {overview.n/overview.users:.2f} 条随机曝光。每次曝光平均观看 {overview.mean_watch_s:.2f} 秒。{overall}。任一主动互动共 {int(overview.action_n):,} 次曝光（{overview.action_rate:.3%}）。

![用户曝光记录分布](charts/user_distribution.png)

![互动发生率](charts/action_rates.png)

## 观看时长与四项互动

{chr(10).join(table)}

在正观看时长分箱内，{other_trends}。零观看段仍有 {int(buckets.loc[buckets.watch_bin.eq(0), 'action_n'].sum()):,} 条互动曝光，说明零值也需保留用于解释日志口径。各行为发生率的比较同时受分箱样本量影响。

![分箱互动率](charts/watch_actions.png)

同看片长区间内仍可比较各观看段，但每层的样本构成与分母有差异。以下为点赞和任一互动的分层结果，完整四项分子见 SQL 导出。

| 视频片长（秒） | 观看段（秒） | 曝光 | 点赞率 | 任一主动互动率 |
|---|---|---:|---:|---:|
{strata_table}

## 视频层面

{len(cohort):,} 个视频达到门槛，{len(videos)-len(cohort):,} 个视频样本不足。四象限阈值为平均观看 {cohort.median_watch_s.iloc[0]:.2f} 秒、任一互动率 {cohort.median_action_rate.iloc[0]:.3%}。

| 象限 | 视频数 |
|---|---:|
{quadrant_table}

![视频平均观看时长分布](charts/video_watch.png)

![四象限](charts/quadrants.png)

## 产品启示

内容诊断可同时展示平均观看、片长归一化观看与分项互动率，并向运营人员显示曝光分母。对高观看低互动视频，可复查片长、内容属性和互动入口。对低观看高互动视频，可复查互动是否集中于少数用户或较短片长。两类视频都适合作为后续定性研究的候选，四象限标签随样本与阈值变化。

## 研究局限与后续方向

随机干预发生于特定用户、候选池、推荐位置和历史窗口。时长与互动均为曝光后观察，相关关系无法识别因果方向。观看可能受自动播放、片长和复看影响，互动还取决于用户习惯及界面入口。稀有行为容易受少量事件影响，用户和视频的重复观测也影响不确定性估计。

后续可比较不同场景下的关联，按用户聚类估计区间，检查视频门槛及截断观看比例下四象限是否稳定，并通过独立问卷或产品实验验证兴趣指标。

本次来源哈希为 `{audit["sha256"]}`。查询结果可在 `data/processed/` 中复核。
"""
    (ROOT / "reports" / "analysis_report.md").write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
