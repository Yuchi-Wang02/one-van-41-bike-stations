-- On the nine overflow days: which stations send the most rides to 14th St, and who rides them?
SELECT t.start_station,
       MAX(t.start_name)                        AS from_station,
       COUNT(*)                                 AS rides,
       ROUND(AVG(t.minutes), 0)                 AS average_minutes,
       ROUND(100.0 * AVG(t.rider = 'casual'))   AS not_members_pct
FROM trips t
JOIN overflow_days o ON o.day = t.end_day
WHERE t.end_station = '31247' AND t.start_station IS NOT NULL
GROUP BY t.start_station
ORDER BY rides DESC
LIMIT 10;
