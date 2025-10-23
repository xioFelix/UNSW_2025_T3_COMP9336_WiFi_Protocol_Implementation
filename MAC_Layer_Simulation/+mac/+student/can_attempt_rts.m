function canRTS = can_attempt_rts(sta, DIFS_slots, waiting, underNAV, sensedBusy)
    % Determine if station can attempt RTS transmission
    % Inputs:
    %   sta         - Station structure
    %   DIFS_slots  - DIFS duration in slots
    %   waiting     - True if station is waiting for CTS/ACK
    %   underNAV    - True if station is under NAV restriction
    %   sensedBusy  - True if medium is sensed busy
    % Output:
    %   canRTS      - True if station can attempt RTS transmission

    canRTS = false;

    % Cannot transmit if station has no packet to send
    if ~sta.want_tx
        return;
    end

    % Cannot transmit if waiting for CTS/ACK response
    if waiting
        return;
    end

    % Cannot transmit if under NAV restriction
    if underNAV
        return;
    end

    % Cannot transmit if medium is sensed busy
    if sensedBusy
        return;
    end

    % Cannot transmit if DIFS requirement is not met
    if sta.idle_run_slots < DIFS_slots
        return;
    end

    % Cannot transmit if backoff counter is not zero
    if isempty(sta.backoff) || sta.backoff ~= 0
        return;
    end

    % All conditions satisfied - can attempt RTS
    canRTS = true;
end