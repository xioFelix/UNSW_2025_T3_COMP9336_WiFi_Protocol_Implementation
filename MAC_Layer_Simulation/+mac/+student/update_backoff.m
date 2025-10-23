function [sta, didCount, atZero] = update_backoff(sta, DIFS_slots, waiting, underNAV, sensedBusy)
    % Update backoff counter based on medium state
    % Inputs:
    %   sta         - Station structure
    %   DIFS_slots  - DIFS duration in slots
    %   waiting     - True if station is waiting for CTS/ACK
    %   underNAV    - True if station is under NAV restriction
    %   sensedBusy  - True if medium is sensed busy
    % Outputs:
    %   sta         - Updated station structure
    %   didCount    - True if backoff decremented this slot
    %   atZero      - True if backoff is at zero (ready to transmit)

    didCount = false;
    atZero = false;

    % Do not count down if station is waiting for CTS/ACK response
    if waiting
        return;
    end

    % Do not count down if station has no packet to send
    if ~sta.want_tx
        return;
    end

    % Do not count down if under NAV restriction
    if underNAV
        return;
    end

    % Do not count down if medium is sensed busy
    if sensedBusy
        return;
    end

    % Check if DIFS requirement is met (idle_run_slots >= DIFS_slots)
    if sta.idle_run_slots < DIFS_slots
        return;
    end

    % DIFS satisfied - can count down backoff
    if isempty(sta.backoff) || sta.backoff == 0
        atZero = true;
    else
        % Decrement backoff counter
        sta.backoff = sta.backoff - 1;
        didCount = true;

        % Check if backoff reached zero after decrement
        if sta.backoff == 0
            atZero = true;
        end
    end
end