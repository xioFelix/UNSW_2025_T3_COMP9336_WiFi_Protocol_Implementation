function on = mkOnAir(tx, rx, type, start_slot, len_slots, collided, rx_ok)
    on.tx         = tx;
    on.rx         = rx;
    on.type       = type;
    on.start_slot = start_slot;
    on.end_slot   = start_slot + len_slots;
    on.collided   = logical(collided);
    on.rx_ok      = logical(rx_ok);
end