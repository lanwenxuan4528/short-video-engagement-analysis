-- result: overview
-- 基本规模与曝光级观看、互动表现。率 = 对应事件曝光数 / 合格曝光数。
SELECT COUNT(*) AS n, COUNT(DISTINCT user_id) AS users,
       COUNT(DISTINCT video_id) AS videos,
       AVG(play_time_ms / 1000.000000) AS mean_watch_s,
       SUM(is_like) AS likes, SUM(is_comment) AS comments,
       SUM(is_follow) AS follows, SUM(is_forward) AS forwards,
       SUM(any_action) AS action_n, AVG(any_action * 1.000000) AS action_rate
FROM eligible_exposure;

-- result: daily
-- 观察日期覆盖与每日样本量。
SELECT `date` AS event_date, COUNT(*) AS n,
       COUNT(DISTINCT user_id) AS users, SUM(any_action) AS action_n
FROM eligible_exposure GROUP BY `date` ORDER BY `date`;
