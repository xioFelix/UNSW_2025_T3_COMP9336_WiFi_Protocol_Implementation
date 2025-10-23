function sched = mkSched(start_slot, tx, rx, type, len_slots)
    sched.start_slot = start_slot;
    sched.tx = tx; sched.rx = rx; sched.type = type;
    sched.len_slots = len_slots;
end