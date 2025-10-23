function ok = canDecode(tx, rx, type, P, dst)
    if strcmp(tx, rx)
        ok = false;
        return;
    end
    ok = false;

    if strcmp(type,'CTS') || strcmp(type,'ACK')
        if ~strcmp(tx,'C')
            ok = false; return;
        end

        isSelf = strcmp(rx, dst);
        if strcmp(type,'CTS')
            if strcmp(rx,'A')
                p = P.A.C.CTS_self; if ~isSelf, p = P.A.C.CTS_side; end
            elseif strcmp(rx,'B')
                p = P.B.C.CTS_self; if ~isSelf, p = P.B.C.CTS_side; end
            else
                p = 0;
            end
        else
            if strcmp(rx,'A')
                p = P.A.C.ACK_self; if ~isSelf, p = P.A.C.ACK_side; end
            elseif strcmp(rx,'B')
                p = P.B.C.ACK_self; if ~isSelf, p = P.B.C.ACK_side; end
            else
                p = 0;
            end
        end
        ok = (rand() < p);
        return;
    end

    if isfield(P,rx) && isfield(P.(rx),tx) && isfield(P.(rx).(tx),type) % 'RTS' / 'DATA'
        ok = (rand() < P.(rx).(tx).(type));
    end
end