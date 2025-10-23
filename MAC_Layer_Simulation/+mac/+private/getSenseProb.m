function p = getSenseProb(H, tx, P_sense)
    switch H
        case 'A'
            if     tx=='B', p = safeField(P_sense.A,'B',0);
            elseif tx=='C', p = safeField(P_sense.A,'C',0);
            else,  p = 0;
            end
        case 'B'
            if     tx=='A', p = safeField(P_sense.B,'A',0);
            elseif tx=='C', p = safeField(P_sense.B,'C',0);
            else,  p = 0;
            end
        otherwise
            p = 0;
    end
end

function v = safeField(s, fname, defaultV)
    if isfield(s, fname), v = s.(fname); else, v = defaultV; end
end