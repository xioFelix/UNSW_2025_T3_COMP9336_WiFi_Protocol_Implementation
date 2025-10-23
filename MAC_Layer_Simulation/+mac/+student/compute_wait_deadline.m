function wait_until = compute_wait_deadline(txType, start_slot, len_slots, SIFS_slots, CTS_slots, ACK_slots)
    % Compute timeout deadline for waiting CTS or ACK response
    % Inputs:
    %   txType      - Transmission type: 'RTS' or 'DATA'
    %   start_slot  - Slot when transmission starts
    %   len_slots   - Duration of transmitted frame in slots
    %   SIFS_slots  - SIFS duration in slots
    %   CTS_slots   - CTS frame duration in slots
    %   ACK_slots   - ACK frame duration in slots
    % Output:
    %   wait_until  - Slot index until which to wait for response

    if strcmp(txType, 'RTS')
        % After sending RTS, wait for: RTS duration + SIFS + CTS duration
        % Timeout if CTS not received by this slot
        wait_until = start_slot + len_slots + SIFS_slots + CTS_slots;

    elseif strcmp(txType, 'DATA')
        % After sending DATA, wait for: DATA duration + SIFS + ACK duration
        % Timeout if ACK not received by this slot
        wait_until = start_slot + len_slots + SIFS_slots + ACK_slots;

    else
        % Unknown transmission type (should not happen)
        wait_until = start_slot + len_slots;
    end
end