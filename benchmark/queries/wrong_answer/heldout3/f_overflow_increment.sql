-- id: f_overflow_increment
-- split: heldout3
-- category: overflow
-- label: faulty
-- ordered: no
-- fault: counter + 1 overflows INT for 2147483647 (error under ANSI, negative wraparound otherwise).
-- evidence: alias next_counter + INT arithmetic without widening
-- reference: reference/f_overflow_increment.sql
SELECT event_id, counter + 1 AS next_counter FROM events
