-- result: watch_buckets
-- 按观看时长分箱统计各行为分子、分母与发生率。
WITH labeled AS (
    SELECT *, CASE WHEN play_time_ms = 0 THEN 0
                   WHEN play_time_ms < 3000 THEN 1
                   WHEN play_time_ms < 10000 THEN 2
                   WHEN play_time_ms < 30000 THEN 3
                   WHEN play_time_ms < 60000 THEN 4
                   ELSE 5 END AS watch_bin
    FROM eligible_exposure
)
SELECT watch_bin, COUNT(*) AS n, SUM(is_like) AS likes,
       SUM(is_comment) AS comments, SUM(is_follow) AS follows,
       SUM(is_forward) AS forwards, SUM(any_action) AS action_n,
       AVG(is_like * 1.00000000) AS like_rate,
       AVG(is_comment * 1.00000000) AS comment_rate,
       AVG(is_follow * 1.00000000) AS follow_rate,
       AVG(is_forward * 1.00000000) AS forward_rate
FROM labeled GROUP BY watch_bin ORDER BY watch_bin;

-- result: duration_strata
-- 以视频片长分层复查观看与互动的关系，保留分母供稀有行为核对。
WITH labeled AS (
    SELECT *, CASE WHEN duration_ms <= 0 THEN 'Unknown'
                   WHEN duration_ms < 10000 THEN '<10 s'
                   WHEN duration_ms < 30000 THEN '10-<30 s'
                   ELSE '30+ s' END AS duration_band,
              CASE WHEN play_time_ms = 0 THEN '0 s'
                   WHEN play_time_ms < 3000 THEN '>0-<3 s'
                   WHEN play_time_ms < 10000 THEN '3-<10 s'
                   ELSE '10+ s' END AS watch_band
    FROM eligible_exposure
)
SELECT duration_band, watch_band, COUNT(*) AS n,
       SUM(is_like) AS likes, SUM(is_comment) AS comments,
       SUM(is_follow) AS follows, SUM(is_forward) AS forwards,
       SUM(any_action) AS action_n, AVG(any_action * 1.00000000) AS action_rate
FROM labeled GROUP BY duration_band, watch_band ORDER BY duration_band, watch_band;
