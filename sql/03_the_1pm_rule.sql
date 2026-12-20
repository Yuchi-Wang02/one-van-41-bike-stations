-- Can the driver know by 1 pm whether the station will overflow?
-- Returns minus departures at 14th St from 5 am to 1 pm, all bikes. The rule: stay at 20 or more.
-- Shown: every March day on which the rule says stay or the station overflowed. The rule misses one, 23 March 2024.
WITH moves AS (
    SELECT end_day AS day, end_hour AS hour, 1 AS bikes FROM trips WHERE end_station = '31247'
    UNION ALL
    SELECT start_day, start_hour, -1 FROM trips WHERE start_station = '31247'
)
SELECT m.day,
       SUM(m.bikes)                                              AS net_by_1pm,
       CASE WHEN SUM(m.bikes) >= 20 THEN 'stay' ELSE 'go' END    AS the_rule_says,
       CASE WHEN o.day IS NULL THEN 'no' ELSE 'yes' END          AS overflowed
FROM moves m
LEFT JOIN overflow_days o ON o.day = m.day
WHERE m.hour >= 5 AND m.hour < 13
GROUP BY m.day, o.day
HAVING SUM(m.bikes) >= 20 OR o.day IS NOT NULL
ORDER BY net_by_1pm DESC;
