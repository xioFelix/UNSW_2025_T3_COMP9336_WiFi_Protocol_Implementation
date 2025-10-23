function [sta, sensedBusy, line] = senseAndUpdateProb(sta, slot, onair, P_sense)

    name = sta.name;

    % Case 1: this STA is transmitting itself
    txSelf = false;
    for k = 1:numel(onair)
        if onair(k).start_slot <= slot && slot < onair(k).end_slot
            if strcmp(onair(k).tx, name)
                txSelf = true;
                break;
            end
        end
    end
    if txSelf
        sensedBusy = true;
        sta.idle_run_slots = 0;
        line = sprintf('SENSE %s: BUSY (self TX)', name);
        return;
    end

    % Case 2: frame currently addressed to this STA
    addrToMe = false;
    for k = 1:numel(onair)
        if onair(k).start_slot <= slot && slot < onair(k).end_slot ...
                && strcmp(onair(k).rx, name)
            addrToMe = true;
            break;
        end
    end
    if addrToMe
        sensedBusy = true;
        sta.idle_run_slots = 0;
        line = sprintf('SENSE %s: BUSY (addressed to me)', name);
        return;
    end

    % Case 3: check medium state (any ongoing TX?)
    mediumBusy = any(arrayfun(@(x) x.start_slot <= slot && slot < x.end_slot, onair));

    if mediumBusy
        % STA-specific sensing probability (default = perfect)
        if isfield(P_sense, name)
            p_correct = P_sense.(name);
        else
            p_correct = 1.0;
        end

        % Decide if busy is detected correctly or mis-detected as idle
        if rand() < p_correct
            sensedBusy = true;   % correctly detect busy
            sta.idle_run_slots = 0;
            line = sprintf('SENSE %s: BUSY (p=%.2f)', name, p_correct);
        else
            sensedBusy = false;  % false idle detection
            sta.idle_run_slots = sta.idle_run_slots + 1;
            line = sprintf('SENSE %s: IDLE (miss busy, p=%.2f)', name, p_correct);
        end
    else
        % Case 4: medium truly idle
        sensedBusy = false;
        sta.idle_run_slots = sta.idle_run_slots + 1;
        line = sprintf('SENSE %s: IDLE (clean)', name);
    end
end