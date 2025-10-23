function pkts = fileToPacketsBytes(filename, MTU)

    bytes = uint8(fileread(filename));
    if isempty(bytes)
        pkts = {};
        return;
    end

    n = numel(bytes);
    nChunks = ceil(n / MTU);
    pkts = cell(1, nChunks);

    idx = 1;
    for k = 1:nChunks
        j = min(idx + MTU - 1, n);
        payload = bytes(idx:j);

        % pad to MTU if needed
        if numel(payload) < MTU
            payload = [payload, zeros(1, MTU - numel(payload), 'uint8')];
        end

        pkts{k} = payload;
        idx = j + 1;
    end
end