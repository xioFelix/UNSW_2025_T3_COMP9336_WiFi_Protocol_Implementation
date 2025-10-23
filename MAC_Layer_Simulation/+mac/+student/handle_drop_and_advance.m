function [sta, moveNext] = handle_drop_and_advance(sta, CWmin)
    % Handle packet drop after exceeding retry limit and advance to next packet
    % Inputs:
    %   sta    - Station structure
    %   CWmin  - Minimum contention window
    % Outputs:
    %   sta       - Updated station structure
    %   moveNext  - True if station has more packets to send

    % Reset CW and retry counter after dropping the failed packet
    sta.CW = CWmin;
    sta.retry = 0;

    % Check if there are more packets to send
    if sta.sent_pkts < sta.target_pkts
        % More packets available - advance to next packet
        sta.want_tx = true;
        moveNext = true;
    else
        % No more packets - stop transmission
        sta.want_tx = false;
        moveNext = false;
    end
end