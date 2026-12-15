-- result: videos
-- 视频粒度分析。平均观看秒数 = 总观看毫秒 / 曝光数 / 1000。
-- 任一主动互动率 = 至少出现一次所选行为的曝光数 / 曝光数。
-- 观看比例敏感性指标 = 正片长样本中逐曝光截断在 1 的比例均值。
WITH per_video AS (
    SELECT video_id, COUNT(*) AS n, COUNT(DISTINCT user_id) AS users,
           AVG(play_time_ms / 1000.000000) AS watch_s,
           SUM(any_action) AS action_n,
           AVG(any_action * 1.00000000) AS action_rate,
           AVG(CASE WHEN duration_ms > 0 THEN
                 LEAST(1.000000, play_time_ms / (duration_ms * 1.000000))
               END) AS capped_watch_ratio
    FROM eligible_exposure GROUP BY video_id
), ranked AS (
    SELECT *, ROW_NUMBER() OVER (ORDER BY watch_s, video_id) AS watch_rank,
              ROW_NUMBER() OVER (ORDER BY action_rate, video_id) AS act_rank,
              COUNT(*) OVER () AS cohort_n
    FROM per_video WHERE n >= 100
), thresholds AS (
    SELECT AVG(CASE WHEN 2 * watch_rank BETWEEN cohort_n AND cohort_n + 2
                    THEN watch_s END) AS median_watch_s,
           AVG(CASE WHEN 2 * act_rank BETWEEN cohort_n AND cohort_n + 2
                    THEN action_rate END) AS median_action_rate
    FROM ranked
)
SELECT p.*, t.median_watch_s, t.median_action_rate,
       CASE WHEN p.n < 100 THEN 'Low sample'
            WHEN p.watch_s >= t.median_watch_s AND p.action_rate >= t.median_action_rate THEN 'High watch / high action'
            WHEN p.watch_s >= t.median_watch_s THEN 'High watch / low action'
            WHEN p.action_rate >= t.median_action_rate THEN 'Low watch / high action'
            ELSE 'Low watch / low action' END AS quadrant
FROM per_video p CROSS JOIN thresholds t ORDER BY p.video_id;
