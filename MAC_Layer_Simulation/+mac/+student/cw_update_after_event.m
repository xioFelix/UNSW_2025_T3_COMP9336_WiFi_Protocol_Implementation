function sta = cw_update_after_event(sta, event, CWmin, CWmax)
    % Update contention window and retry counter after transmission events
    % Inputs:
    %   sta    - Station structure
    %   event  - Event type: 'success', 'cts_timeout', or 'ack_timeout'
    %   CWmin  - Minimum contention window
    %   CWmax  - Maximum contention window
    % Output:
    %   sta    - Updated station structure

    if strcmp(event, 'success')
        % Successful transmission - reset CW and retry counter
        sta.CW = CWmin;
        sta.retry = 0;

    elseif strcmp(event, 'cts_timeout') || strcmp(event, 'ack_timeout')
        % Transmission failed - increment retry counter
        sta.retry = sta.retry + 1;

        % Double contention window (exponential backoff)
        % CW = min(2 * (CW + 1) - 1, CWmax)
        new_CW = 2 * (sta.CW + 1) - 1;
        sta.CW = min(new_CW, CWmax);
    end
end