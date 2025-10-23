function s = mergeStruct(base, over)
    s = base;
    if ~isstruct(over), return; end
    uf = fieldnames(over);
    for i = 1:numel(uf)
        k = uf{i};
        if isstruct(over.(k))
            if isfield(s,k) && isstruct(s.(k))
                s.(k) = mac.private.mergeStruct(s.(k), over.(k));
            else
                s.(k) = over.(k);
            end
        else
            s.(k) = over.(k);
        end
    end
end