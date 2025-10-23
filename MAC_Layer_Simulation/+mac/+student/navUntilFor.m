function nav_to = navUntilFor(ftype, end_slot, lenCTS, lenDATA, lenACK, SIFS)
    % Compute NAV (Network Allocation Vector) deadline after hearing a frame
    % The NAV indicates how long the medium will be reserved
    % Inputs:
    %   ftype    - Frame type: 'RTS', 'CTS', or 'DATA'
    %   end_slot - Slot when current frame ends
    %   lenCTS   - CTS frame duration in slots
    %   lenDATA  - DATA frame duration in slots
    %   lenACK   - ACK frame duration in slots
    %   SIFS     - SIFS duration in slots
    % Output:
    %   nav_to   - Slot index until which NAV is asserted

    if strcmp(ftype, 'RTS')
        % RTS heard: reserve for CTS + SIFS + DATA + SIFS + ACK
        nav_to = end_slot + SIFS + lenCTS + SIFS + lenDATA + SIFS + lenACK;

    elseif strcmp(ftype, 'CTS')
        % CTS heard: reserve for DATA + SIFS + ACK
        nav_to = end_slot + SIFS + lenDATA + SIFS + lenACK;

    elseif strcmp(ftype, 'DATA')
        % DATA heard: reserve for ACK
        nav_to = end_slot + SIFS + lenACK;

    else
        % Unknown frame type (should not happen)
        nav_to = end_slot;
    end
end