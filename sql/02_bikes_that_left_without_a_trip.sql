-- At least how many classic bikes left 14th St without a trip record, on every March day?
-- Keep a running count of returns minus departures. Its biggest rise from any earlier low point can be
-- at most 27, the number of docks. Whatever is above 27 was taken out by hand.

-- moves: one line per bike, +1 for a return and -1 for a departure.
WITH moves AS (
    SELECT end_day AS day, end_time AS at, 1 AS bikes, rowid AS k FROM trips
    WHERE end_station = '31247' AND bike = 'classic_bike'
    UNION ALL
    SELECT start_day, start_time, -1, rowid FROM trips
    WHERE start_station = '31247' AND bike = 'classic_bike'
),
-- running: the count after each bike, from 0 at midnight. The row number k only settles ties.
running AS (
    SELECT day, at, bikes, k,
           SUM(bikes) OVER (PARTITION BY day ORDER BY at, bikes, k ROWS UNBOUNDED PRECEDING) AS count_now
    FROM moves
),
-- low: the lowest count so far that day. MIN(0, x) takes the smaller of two values: the count starts at 0.
low AS (
    SELECT day, count_now,
           MIN(0, MIN(count_now) OVER (PARTITION BY day ORDER BY at, bikes, k ROWS UNBOUNDED PRECEDING)) AS lowest_so_far
    FROM running
)
SELECT day,
       MAX(count_now - lowest_so_far)       AS biggest_rise,
       27                                   AS docks,
       MAX(count_now - lowest_so_far) - 27  AS taken_out_by_hand
FROM low
GROUP BY day
HAVING MAX(count_now - lowest_so_far) > 27
ORDER BY day;
