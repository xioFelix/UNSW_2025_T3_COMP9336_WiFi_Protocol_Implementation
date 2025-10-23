function s = mkSta(name)
    s.name            = char(name);
    s.nav_until_slot  = 0;
    s.idle_run_slots  = 0;
    s.CW              = 15;
    s.retry           = 0;
    s.backoff         = [];
    s.wait_cts_until  = -1;
    s.wait_ack_until  = -1;
end