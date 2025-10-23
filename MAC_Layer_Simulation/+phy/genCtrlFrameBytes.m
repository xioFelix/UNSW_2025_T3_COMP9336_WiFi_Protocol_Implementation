function bytes = genCtrlFrameBytes(type, varargin)

    switch upper(type)
        case 'RTS'
            cfg = wlanMACFrameConfig('FrameType','RTS', ...
                'Address1', varargin{1}, 'Address2', varargin{2});
        case 'CTS'
            cfg = wlanMACFrameConfig('FrameType','CTS', ...
                'Address1', varargin{1});
        case 'ACK'
            cfg = wlanMACFrameConfig('FrameType','ACK', ...
                'Address1', varargin{1});
        otherwise
            error('Unsupported frame type: %s', type);
    end

    [hexStr, ~] = wlanMACFrame(cfg);

    bytes = uint8(hex2dec(cellstr(hexStr)));
end