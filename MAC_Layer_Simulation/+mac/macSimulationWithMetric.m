function macSimulationWithMetric(cfg)
    %% ---------- Initialization ----------
    % 1) Reproducibility & output directory
    rng(cfg.rngSeed);
    tag    = cfg.tag;
    outdir = fullfile(cfg.outputRoot, ['out_' tag]);
    if ~exist(outdir,'dir'), mkdir(outdir); end

    % 2) Logging
    fid = fopen(fullfile(outdir, cfg.logFileName),'w');

    % 3) Time base
    SlotTime   = cfg.slotTime_s;
    SIFS       = cfg.SIFS_s;
    SIFS_slots = ceil(SIFS / SlotTime);
    DIFS_slots = SIFS_slots + cfg.DIFS_extra;

    % 4) Retry limit
    RETRY_LIMIT = cfg.retryLimit;

    % 5) WLAN configs
    cfgCtrl = wlanNonHTConfig('MCS',cfg.MCS_ctrl,'ChannelBandwidth',cfg.ChannelBandwidth);

    % 6) Payload per station
    fileA = cfg.A.file;  MTU_A = cfg.A.MTU;
    pktsA = utils.fileToPacketsBytes(fileA, MTU_A);

    fileB = cfg.B.file;  MTU_B = cfg.B.MTU;
    pktsB = utils.fileToPacketsBytes(fileB, MTU_B);

    %% ---------- Construct RTS/CTS/ACK ----------
    addrA = cfg.addr.A;
    addrC = cfg.addr.C;
    rtsA = phy.genCtrlFrameBytes('RTS', addrC, addrA);
    ctsA = phy.genCtrlFrameBytes('CTS', addrA);
    ackA = phy.genCtrlFrameBytes('ACK', addrA);
    
    mac_hdr   = zeros(1, cfg.macHdrLen_bytes, 'uint8');
    fcs_bytes = zeros(1, cfg.fcsLen_bytes, 'uint8');

    % station A
    fixed_msdu_bytes_A = zeros(1, MTU_A, 'uint8');
    psdu_len_A = numel([mac_hdr, fixed_msdu_bytes_A, fcs_bytes]);
    
    cfgDataA = wlanNonHTConfig('MCS', cfg.A.MCS_data, 'ChannelBandwidth', cfg.ChannelBandwidth);
    cfgDataA.PSDULength = psdu_len_A;
    
    DATA_slots_A = ceil(phy.txTimeFromWaveformBytes(cfgDataA, ...
        [mac_hdr, fixed_msdu_bytes_A, fcs_bytes]) / SlotTime);
    
    % station B
    fixed_msdu_bytes_B = zeros(1, MTU_B, 'uint8');
    psdu_len_B = numel([mac_hdr, fixed_msdu_bytes_B, fcs_bytes]);
    
    cfgDataB = wlanNonHTConfig('MCS', cfg.B.MCS_data, 'ChannelBandwidth', cfg.ChannelBandwidth);
    cfgDataB.PSDULength = psdu_len_B;
    
    DATA_slots_B = ceil(phy.txTimeFromWaveformBytes(cfgDataB, ...
        [mac_hdr, fixed_msdu_bytes_B, fcs_bytes]) / SlotTime);
    
    % Pack for lookup
    PHY.A = struct('MTU',MTU_A,'DATA_slots',DATA_slots_A,'psdu_len',psdu_len_A);
    PHY.B = struct('MTU',MTU_B,'DATA_slots',DATA_slots_B,'psdu_len',psdu_len_B);

    %% ---------- Airtimes (ceil to slot) ----------
    lenRTS = numel(rtsA);
    lenCTS = numel(ctsA);
    lenACK = numel(ackA);

    cfgRTS = cfgCtrl;  cfgRTS.PSDULength = lenRTS;
    cfgCTS = cfgCtrl;  cfgCTS.PSDULength = lenCTS;
    cfgACK = cfgCtrl;  cfgACK.PSDULength = lenACK;

    RTS_slots = ceil(phy.txTimeFromWaveformBytes(cfgRTS, rtsA) / SlotTime);
    CTS_slots = ceil(phy.txTimeFromWaveformBytes(cfgCTS, ctsA) / SlotTime);
    ACK_slots = ceil(phy.txTimeFromWaveformBytes(cfgACK, ackA) / SlotTime);

    fprintf(fid,'=== Timing (slots & us) ===\n');
    fprintf(fid,'Slot=%dus | SIFS=%d(%.2fus) | DIFS=%d(%.2fus)\n', ...
        round(SlotTime*1e6), SIFS_slots, SIFS_slots*SlotTime*1e6, ...
        DIFS_slots, DIFS_slots*SlotTime*1e6);
    fprintf(fid,'RTS=%d(%.2fus) | CTS=%d(%.2fus) | ACK=%d(%.2fus)\n\n', ...
        RTS_slots, RTS_slots*SlotTime*1e6, ...
        CTS_slots, CTS_slots*SlotTime*1e6, ...
        ACK_slots, ACK_slots*SlotTime*1e6);
    fprintf(fid,'=== Per-STA payload & DATA ===\n');
    fprintf(fid,'A: MTU=%dB, PSDU=%dB, DATA=%d slots (%.2fus)\n', ...
        PHY.A.MTU, PHY.A.psdu_len, PHY.A.DATA_slots, PHY.A.DATA_slots*SlotTime*1e6);
    fprintf(fid,'B: MTU=%dB, PSDU=%dB, DATA=%d slots (%.2fus)\n\n', ...
        PHY.B.MTU, PHY.B.psdu_len, PHY.B.DATA_slots, PHY.B.DATA_slots*SlotTime*1e6);

    %% ---------- Stations ----------
    STAs(1) = mac.mkSta('A'); STAs(2) = mac.mkSta('B');
    CWmin = cfg.CWmin; 
    CWmax = cfg.CWmax;
    
    for i = 1:numel(STAs)
        STAs(i).CW = CWmin; STAs(i).retry = 0;
        STAs(i).delivered_bytes = 0;
        STAs(i).wait_cts_until = -1; STAs(i).wait_ack_until = -1;
        STAs(i).nav_until_slot = -1;
        if STAs(i).name == 'A'
            STAs(i).target_pkts = numel(pktsA);
        else
            STAs(i).target_pkts = numel(pktsB);
        end
        STAs(i).sent_pkts   = 0;
        STAs(i).want_tx     = (STAs(i).target_pkts > 0);
        STAs(i).backoff = randi([1 STAs(i).CW]);
    end

    %% ---------- Sensing & decoding probabilities ----------
    P       = cfg.P;        % link-level decoding probabilities
    P_sense = cfg.P_sense;  % energy detection probabilities per STA

    %% ---------- Metrics init ----------
    Metrics = struct( ...
        'slots_total', 0, ...
        'air_busy_slots', 0, ...
        'idle_slots', 0, ...
        'nav_hold_slots', struct('A',0,'B',0), ...
        'frames', struct( ...
            'RTS',struct('tx',0,'ok',0,'collided',0), ...
            'CTS',struct('tx',0,'ok',0,'collided',0), ...
            'DATA',struct('tx',0,'ok',0,'collided',0), ...
            'ACK',struct('tx',0,'ok',0,'collided',0) ...
        ), ...
        'succ_bytes', struct('A',0,'B',0), ...
        'cts_timeouts', struct('A',0,'B',0), ...
        'ack_timeouts', struct('A',0,'B',0), ...
        'retries_total', struct('A',0,'B',0), ...
        'CW_sum', struct('A',0,'B',0), ...
        'CW_count', struct('A',0,'B',0), ...
        'delays_slots', struct('A',[],'B',[]), ...
        'pkt_t0', containers.Map('KeyType','char','ValueType','double'), ...
        'false_idle', struct('A',0,'B',0), ...
        'false_busy', struct('A',0,'B',0), ...
        'nav_set_events', 0, ...
        'CW_trace', struct('A',[],'B',[]), ...
        'drops', struct('A',0,'B',0), ...
        'retry_hist', struct('A',[],'B',[]), ...
        'first_active_slot', struct('A',Inf,'B',Inf), ...
        'finish_slot',       struct('A',Inf,'B',Inf), ...
        'succ_log',          struct('A',[],'B',[]), ...
        'delays_slots_drop', struct('A',[],'B',[]) ...
    );

    %% ---------- Medium ----------
    onair     = struct('tx',{},'rx',{},'type',{},'start_slot',{},'end_slot',{},'collided',{},'rx_ok',{}); 
    scheduled = struct('start_slot',{},'tx',{},'rx',{},'type',{},'len_slots',{});
    
    %% ---------- Per-slot loop ----------
    idxA = find(strcmp({STAs.name},'A'),1);
    idxB = find(strcmp({STAs.name},'B'),1);

    slot = 0;
    while true
        lines = {};
        firstSlotChecked = struct('A',false,'B',false);
        firstSlotHeard   = struct('A',false,'B',false);

        % 1) Finish frames on current slot; schedule next by SIFS
        if ~isempty(onair)
            ended = [];
            for k = 1:numel(onair)
                if onair(k).end_slot == slot
                    fr = onair(k);

                    if strcmp(fr.type,'RTS') && ~fr.collided && fr.rx_ok
                        scheduled(end+1) = mac.mkSched(slot+SIFS_slots,'C',fr.tx,'CTS',CTS_slots);
                        lines{end+1} = sprintf('SCHED: CTS at %d (RTS ok %s->C)', slot+SIFS_slots, fr.tx);

                    elseif strcmp(fr.type,'CTS')
                        if ~fr.collided && fr.rx_ok
                            start_at = slot + SIFS_slots;
                            dataTx = fr.rx;
                            lenDATA = PHY.(dataTx).DATA_slots;
                            
                            scheduled(end+1) = mac.mkSched(start_at, dataTx, 'C', 'DATA', lenDATA);

                            lines{end+1} = sprintf('SCHED: DATA at slot %d (%s->C) len=%d', start_at, dataTx, lenDATA);

                            idx = find(strcmp({STAs.name}, fr.rx));
                            if ~isempty(idx)
                                STAs(idx).wait_cts_until = -1;
                                lines{end+1} = sprintf('CLR: wait_cts_until for %s at slot %d (CTS ok)', fr.rx, slot);
                            end
                        else
                            lines{end+1} = 'CTS not ok (collision or not decoded)';
                        end

                    elseif strcmp(fr.type,'DATA') && ~fr.collided && fr.rx_ok
                        scheduled(end+1) = mac.mkSched(slot+SIFS_slots,'C',fr.tx,'ACK',ACK_slots);
                        lines{end+1} = sprintf('SCHED: ACK at %d (C->%s)', slot+SIFS_slots, fr.tx);

                    elseif strcmp(fr.type,'ACK') && ~fr.collided && fr.rx_ok
                        idx = find(strcmp({STAs.name}, fr.rx));
                        if ~isempty(idx)
                            who = STAs(idx).name;
                            delivered_len = PHY.(who).MTU;

                            Metrics.succ_log.(who)(end+1, :) = [slot, delivered_len];

                            STAs(idx).delivered_bytes = STAs(idx).delivered_bytes + delivered_len;
                            STAs(idx).sent_pkts = STAs(idx).sent_pkts + 1;

                            if (STAs(idx).sent_pkts == STAs(idx).target_pkts) && isinf(Metrics.finish_slot.(who))
                                Metrics.finish_slot.(who) = slot;
                            end

                            % Metrics: per-MSDU delay from first RTS to this successful ACK
                            key_done = sprintf('%s_%d', who, STAs(idx).sent_pkts);
                            if isKey(Metrics.pkt_t0, key_done)
                                d_slots = slot - Metrics.pkt_t0(key_done);
                                Metrics.delays_slots.(who)(end+1) = d_slots;
                                remove(Metrics.pkt_t0, key_done);
                            end
                            
                            Metrics.succ_bytes.(who) = Metrics.succ_bytes.(who) + delivered_len;

                            lines{end+1} = sprintf('DELIVER: MSDU from %s ok (%dB)', fr.rx, delivered_len);

                            STAs(idx) = mac.student.cw_update_after_event(STAs(idx), 'success', CWmin, CWmax);

                            STAs(idx).wait_cts_until = -1; STAs(idx).wait_ack_until = -1;
                            lines{end+1} = sprintf('CLR: wait_ack_until for %s at slot %d (ACK ok)', fr.rx, slot);

                            if STAs(idx).sent_pkts < STAs(idx).target_pkts
                                STAs(idx).want_tx = true;
                                STAs(idx).backoff = randi([1 STAs(idx).CW]);
                                lines{end+1} = sprintf('%s: prepare next packet (%d/%d done), new bo=%d', ...
                                    STAs(idx).name, STAs(idx).sent_pkts, STAs(idx).target_pkts, STAs(idx).backoff);
                            else
                                STAs(idx).want_tx = false;
                                lines{end+1} = sprintf('%s finished all %d packets', STAs(idx).name, STAs(idx).target_pkts);
                            end
                        end
                    end

                    % Metrics: end-of-frame stats
                    if fr.collided
                        Metrics.frames.(fr.type).collided = Metrics.frames.(fr.type).collided + 1;
                    elseif fr.rx_ok
                        Metrics.frames.(fr.type).ok = Metrics.frames.(fr.type).ok + 1;
                    end

                    lines{end+1} = sprintf('END: %s->%s %s%s', fr.tx, fr.rx, fr.type, ...
                        mac.private.iff(fr.collided,' COLLISION', mac.private.iff(~fr.rx_ok,' (not decoded)',' success')));

                    ended(end+1) = k;
                end
            end
            if ~isempty(ended)
                onair(ended) = [];
            end
        end

        % 2) Trigger scheduled frames
        if ~isempty(scheduled)
            starts_now = find([scheduled.start_slot] == slot);

            overlap_with_existing = ~isempty(onair) && any(slot < [onair.end_slot]);
            multi_start_this_slot = numel(starts_now) > 1;
            will_collide = overlap_with_existing || multi_start_this_slot;

            if overlap_with_existing
                for k = 1:numel(onair)
                    if onair(k).end_slot > slot
                        onair(k).collided = true;
                    end
                end
            end

            hear_q = struct('H',{},'tx',{},'rx',{},'type',{},'end_slot',{},'lenDATA_nav',{});

            for j = starts_now
                s = scheduled(j);

                if ~strcmp(s.type,'RTS')
                    lines{end+1} = sprintf('SIFS satisfied at slot %d', slot);
                end

                collided = will_collide;
                rx_ok = (~collided) && mac.private.canDecode(s.tx, s.rx, s.type, P, s.rx);

                onair(end+1) = mac.mkOnAir(s.tx, s.rx, s.type, slot, s.len_slots, collided, rx_ok);

                lines{end+1} = sprintf('TX_START %s->%s %s [%d,%d)%s%s', ...
                    s.tx,s.rx,s.type,slot,slot+s.len_slots, ...
                    mac.private.iff(collided,' COLLISION',''), mac.private.iff(~collided && ~rx_ok,' (not decodable at RX)',''));

                Metrics.frames.(s.type).tx = Metrics.frames.(s.type).tx + 1;

                if strcmp(s.type,'RTS')
                    idx = find(strcmp({STAs.name}, s.tx));

                    key = sprintf('%s_%d', STAs(idx).name, STAs(idx).sent_pkts + 1);
                    if ~isKey(Metrics.pkt_t0, key)
                        Metrics.pkt_t0(key) = slot;
                    end

                    if ~isempty(idx)
                        STAs(idx).wait_cts_until = mac.student.compute_wait_deadline('RTS', slot, s.len_slots, SIFS_slots, CTS_slots, ACK_slots);
                        lines{end+1} = sprintf('SET: wait_cts_until for %s = %d', ...
                            s.tx, STAs(idx).wait_cts_until);
                    end

                    if isinf(Metrics.first_active_slot.(s.tx))
                        Metrics.first_active_slot.(s.tx) = slot;
                    end
                end

                if strcmp(s.type,'DATA')
                    idx = find(strcmp({STAs.name}, s.tx));
                    if ~isempty(idx)
                        STAs(idx).wait_ack_until = mac.student.compute_wait_deadline('DATA', slot, s.len_slots, SIFS_slots, CTS_slots, ACK_slots);
                        lines{end+1} = sprintf('SET: wait_ack_until for %s = %d', ...
                            s.tx, STAs(idx).wait_ack_until);
                    end
                end

                if ~collided
                    hearers = {'A','B'};
                    for h = 1:numel(hearers)
                        H = hearers{h};

                        if strcmp(H, s.tx)
                            continue;
                        end

                        if strcmp(s.type,'ACK')
                            continue;
                        end
                
                        if ( strcmp(s.type,'CTS') && strcmp(H, s.rx) )
                            continue;
                        end

                        idxH = find(strcmp({STAs.name}, H));
                        if ~isempty(idxH) && (slot < STAs(idxH).nav_until_slot)
                            continue;
                        end

                        if ~isempty(idxH) && (STAs(idxH).sent_pkts >= STAs(idxH).target_pkts)
                            continue;
                        end

                        p_energy = P_sense.(H);
                        heard_energy = (rand() < p_energy);

                        firstSlotChecked.(H) = true;
                        firstSlotHeard.(H)   = heard_energy;

                        if ~heard_energy
                            lines{end+1} = sprintf('HEAR[%s] %s->%s %s: no energy at start slot', ...
                                                   H, s.tx, s.rx, s.type);
                            continue;
                        end
                
                        end_slot = slot + s.len_slots;
                        if strcmp(s.type,'RTS')
                            dataSender      = s.tx;
                            lenDATA_for_nav = PHY.(dataSender).DATA_slots;
                        elseif strcmp(s.type,'CTS')
                            dataSender      = s.rx;
                            lenDATA_for_nav = PHY.(dataSender).DATA_slots;
                        elseif strcmp(s.type,'DATA')
                            lenDATA_for_nav = s.len_slots;
                        else
                            lenDATA_for_nav = 0;
                        end

                        hear_q(end+1) = struct('H',H,'tx',s.tx,'rx',s.rx,'type',s.type, ...
                                               'end_slot',end_slot,'lenDATA_nav',lenDATA_for_nav);
                    end
                end
            end
            scheduled(starts_now) = [];
        end


        % 3) Sense all STAs
        sensedBusyVec = false(1, numel(STAs));

        for i = 1:numel(STAs)
            nm = STAs(i).name;

            if STAs(i).sent_pkts >= STAs(i).target_pkts
                sensedBusyVec(i) = false;
                lines{end+1} = sprintf('SENSE %s: SKIP (finished)', nm);
                continue;
            end
        
            if slot < STAs(i).nav_until_slot
                sensedBusyVec(i) = true;
                STAs(i).idle_run_slots = 0;
                lines{end+1} = sprintf('SENSE %s: SKIP (under NAV until %d)', nm, STAs(i).nav_until_slot);
                continue;
            end
        
            if slot == STAs(i).nav_until_slot
                STAs(i).idle_run_slots = 0;
                lines{end+1} = sprintf('NAV cleared for %s at slot %d -> reset idle_run_slots', nm, slot);
            end
            
            if firstSlotChecked.(nm)
                if firstSlotHeard.(nm)
                    sensedBusyVec(i) = true;
                    STAs(i).idle_run_slots = 0;
                    lines{end+1} = sprintf('SENSE %s: BUSY (p=%.2f)', nm, P_sense.(nm));
                else
                    sensedBusyVec(i) = false;
                    STAs(i).idle_run_slots = STAs(i).idle_run_slots + 1;
                    lines{end+1} = sprintf('SENSE %s: IDLE (miss busy, p=%.2f)', nm, P_sense.(nm));
                end
                continue;
            end
        
            [STAs(i), sensedBusyVec(i), line] = mac.senseAndUpdateProb(STAs(i), slot, onair, P_sense);
            lines{end+1} = line;
        end

        % 3.5) Apply NAV based on first-slot candidates
        if exist('hear_q','var') && ~isempty(hear_q)
            for q = 1:numel(hear_q)
                H = hear_q(q).H;
                idxH = find(strcmp({STAs.name}, H), 1);
                if isempty(idxH), continue; end
                
                if STAs(idxH).sent_pkts >= STAs(idxH).target_pkts
                    continue;
                end
        
                ok = mac.private.canDecode(hear_q(q).tx, H, hear_q(q).type, P, hear_q(q).rx);
                if ~ok
                    lines{end+1} = sprintf('HEAR[%s] %s->%s %s: energy yes, decode NO (no NAV)', ...
                                           H, hear_q(q).tx, hear_q(q).rx, hear_q(q).type);
                    continue;
                end
        
                nav_to = mac.student.navUntilFor( ...
                            hear_q(q).type, hear_q(q).end_slot, ...
                            CTS_slots, hear_q(q).lenDATA_nav, ACK_slots, SIFS_slots);
        
                newNAV = max(STAs(idxH).nav_until_slot, nav_to);
                if newNAV ~= STAs(idxH).nav_until_slot
                    STAs(idxH).nav_until_slot = newNAV;
                    STAs(idxH).idle_run_slots = 0;
                    Metrics.nav_set_events = Metrics.nav_set_events + 1;
                    lines{end+1} = sprintf('NAV[%s] set to %d by %s %s->%s (sense+decode ok)', ...
                                           H, newNAV, hear_q(q).type, hear_q(q).tx, hear_q(q).rx);
                end
            end
            clear hear_q;
        end

        % 4) Backoff（limited by NAV / CW）
        for i = 1:numel(STAs)
            waiting  = (STAs(i).wait_cts_until >= 0) || (STAs(i).wait_ack_until >= 0);
            underNAV = (slot < STAs(i).nav_until_slot);
            [STAs(i), didCount, atZero] = mac.student.update_backoff( ...
                STAs(i), DIFS_slots, waiting, underNAV, sensedBusyVec(i));

            if didCount
                lines{end+1} = sprintf('DIFS ok at %d: %s bo=%d', ...
                    slot, STAs(i).name, STAs(i).backoff);
            elseif atZero
                lines{end+1} = sprintf('DIFS ok at %d: %s bo=0', ...
                    slot, STAs(i).name);
            end
        end

        % 5) Attempt RTS
        ready = [];
        for i = 1:numel(STAs)
            waiting  = (STAs(i).wait_cts_until >= 0) || (STAs(i).wait_ack_until >= 0);
            underNAV = (slot < STAs(i).nav_until_slot);

            canRTS = mac.student.can_attempt_rts(STAs(i), DIFS_slots, waiting, underNAV, sensedBusyVec(i));

            if canRTS, ready(end+1) = i; end
        end

        if ~isempty(ready)
            if numel(ready) > 1
                lines{end+1} = sprintf('COLLISION: concurrent RTS by {%s} at %d', ...
                    strjoin({STAs(ready).name},','), slot);
            end
            for r = 1:numel(ready)
                i = ready(r);
                start_at = slot + 1;
                scheduled(end+1) = mac.mkSched(start_at, STAs(i).name, 'C', 'RTS', RTS_slots);
                lines{end+1} = sprintf('SCHED: %s RTS at %d', STAs(i).name, start_at);

            end
        end

        % 6) CTS timeout
        for i = 1:numel(STAs)
            if STAs(i).wait_cts_until >= 0 && slot >= STAs(i).wait_cts_until
                STAs(i) = mac.student.cw_update_after_event(STAs(i), 'cts_timeout', CWmin, CWmax);

                STAs(i).backoff = randi([1 STAs(i).CW]);
                lines{end+1} = sprintf('TIMEOUT: %s waiting CTS -> retry=%d, CW=%d, new bo=%d', ...
                                       STAs(i).name, STAs(i).retry, STAs(i).CW, STAs(i).backoff);

                nm = STAs(i).name;
                Metrics.cts_timeouts.(nm)  = Metrics.cts_timeouts.(nm) + 1;
                Metrics.retries_total.(nm) = Metrics.retries_total.(nm) + 1;

                STAs(i).idle_run_slots = 1;
                STAs(i).wait_cts_until = -1;

                if STAs(i).retry > RETRY_LIMIT
                    nm = STAs(i).name;
                    Metrics.drops.(nm) = Metrics.drops.(nm) + 1;
                    Metrics.retry_hist.(nm)(end+1) = STAs(i).retry;

                    key_drop = sprintf('%s_%d', nm, STAs(i).sent_pkts + 1);
                    if isKey(Metrics.pkt_t0, key_drop)
                        d_slots_drop = slot - Metrics.pkt_t0(key_drop);
                        Metrics.delays_slots_drop.(nm)(end+1) = d_slots_drop;
                        remove(Metrics.pkt_t0, key_drop);
                    end

                    [STAs(i), moveNext] = mac.student.handle_drop_and_advance(STAs(i), CWmin);

                    if moveNext
                        STAs(i).backoff = randi([1 STAs(i).CW]);
                        lines{end+1} = sprintf('%s DROP (retry>%d): move to next MSDU #%d, new CW=%d bo=%d', ...
                                               nm, RETRY_LIMIT, STAs(i).sent_pkts+1, STAs(i).CW, STAs(i).backoff);
                    else
                        lines{end+1} = sprintf('%s DROP (retry>%d): no more MSDU, stop', nm, RETRY_LIMIT);
                    end
                end
            end
        end

        % 6.5) ACK timeout
        for i = 1:numel(STAs)
            if STAs(i).wait_ack_until >= 0 && slot >= STAs(i).wait_ack_until
                STAs(i) = mac.student.cw_update_after_event(STAs(i), 'ack_timeout', CWmin, CWmax);

                STAs(i).backoff = randi([1 STAs(i).CW]);
                lines{end+1} = sprintf('TIMEOUT: %s waiting ACK -> retry=%d, CW=%d, new bo=%d', ...
                                       STAs(i).name, STAs(i).retry, STAs(i).CW, STAs(i).backoff);

                nm = STAs(i).name;
                Metrics.ack_timeouts.(nm)  = Metrics.ack_timeouts.(nm) + 1;
                Metrics.retries_total.(nm) = Metrics.retries_total.(nm) + 1;

                STAs(i).idle_run_slots = 1;
                STAs(i).wait_ack_until = -1;

                if STAs(i).retry > RETRY_LIMIT
                    nm = STAs(i).name;

                    Metrics.drops.(nm) = Metrics.drops.(nm) + 1;
                    Metrics.retry_hist.(nm)(end+1) = STAs(i).retry;

                    key_drop = sprintf('%s_%d', nm, STAs(i).sent_pkts + 1);
                    if isKey(Metrics.pkt_t0, key_drop)
                        d_slots_drop = slot - Metrics.pkt_t0(key_drop);
                        Metrics.delays_slots_drop.(nm)(end+1) = d_slots_drop;
                        remove(Metrics.pkt_t0, key_drop);
                    end

                    [STAs(i), moveNext] = mac.student.handle_drop_and_advance(STAs(i), CWmin);

                    if moveNext
                        STAs(i).backoff = randi([1 STAs(i).CW]);
                        lines{end+1} = sprintf('%s DROP (retry>%d): move to next MSDU #%d, new CW=%d bo=%d', ...
                                               nm, RETRY_LIMIT, STAs(i).sent_pkts+1, STAs(i).CW, STAs(i).backoff);
                    else
                        lines{end+1} = sprintf('%s DROP (retry>%d): no more MSDU, stop', nm, RETRY_LIMIT);
                    end
                end
            end
        end

        % 7) Snapshot
        if isempty(onair)
            lines{end+1} = 'ONAIR: none';
        else
            for k = 1:numel(onair)
                lines{end+1} = sprintf('ONAIR: %s->%s %s [%d,%d)%s%s', ...
                    onair(k).tx,onair(k).rx,onair(k).type, onair(k).start_slot,onair(k).end_slot, ...
                    mac.private.iff(onair(k).collided,' COLLISION',''), mac.private.iff(~onair(k).collided && ~onair(k).rx_ok,' (not decodable at RX)',''));
            end
        end
        
        %% ---- Generate per-slot metrics ----
        isBusyPhys = ~isempty(onair) && any(slot < [onair.end_slot]);
        if isBusyPhys
            Metrics.air_busy_slots = Metrics.air_busy_slots + 1;
        else
            Metrics.idle_slots = Metrics.idle_slots + 1;
        end
        
        % NAV hold time
        for ii = 1:numel(STAs)
            if STAs(ii).sent_pkts >= STAs(ii).target_pkts
                continue;
            end

            if slot < STAs(ii).nav_until_slot
                Metrics.nav_hold_slots.(STAs(ii).name) = Metrics.nav_hold_slots.(STAs(ii).name) + 1;
            end
        end
        
        % sensing quality (false idle/busy)
        for ii = 1:numel(STAs)
            if STAs(ii).sent_pkts >= STAs(ii).target_pkts
                continue;
            end
            nm = STAs(ii).name;
            sb = sensedBusyVec(ii);
            if isBusyPhys && ~sb, Metrics.false_idle.(nm) = Metrics.false_idle.(nm) + 1; end
            if ~isBusyPhys && sb, Metrics.false_busy.(nm) = Metrics.false_busy.(nm) + 1; end
        end
        
        % CW stats
        for ii = 1:numel(STAs)
            if STAs(ii).sent_pkts >= STAs(ii).target_pkts
                continue;
            end

            nm = STAs(ii).name;
            Metrics.CW_sum.(nm) = Metrics.CW_sum.(nm) + STAs(ii).CW;
            Metrics.CW_count.(nm) = Metrics.CW_count.(nm) + 1;
        end
        
        Metrics.slots_total = Metrics.slots_total + 1;

        Metrics.CW_trace.A(end+1) = STAs(idxA).CW;
        Metrics.CW_trace.B(end+1) = STAs(idxB).CW;

        %% ---- Print for this slot ----
        fprintf(fid,'==== slot %d ====\n', slot);
        for i = 1:numel(lines), fprintf(fid,'%s\n', lines{i}); end

        %% ---- Exit of the Loop ----
        all_done = all([STAs.sent_pkts] >= [STAs.target_pkts]);
        if all_done && isempty(onair) && isempty(scheduled)

            % finalize metrics
            total_time_s = Metrics.slots_total * SlotTime;
            A_bytes = Metrics.succ_bytes.A; 
            B_bytes = Metrics.succ_bytes.B;
            goodput_bps = 8*(A_bytes + B_bytes) / max(total_time_s, eps);

            [J_overlap, gpA_ov, gpB_ov] = mac.private.calOverlapFairness(Metrics, SlotTime);

            % delay stats helper
            stat = @(v)[mean(v),median(v),prctile(v,95)];
            if isempty(Metrics.delays_slots.A), da=[NaN NaN NaN]; else, da=stat(Metrics.delays_slots.A)*SlotTime*1e3; end % ms
            if isempty(Metrics.delays_slots.B), db=[NaN NaN NaN]; else, db=stat(Metrics.delays_slots.B)*SlotTime*1e3; end % ms
            
            fprintf(fid,'== Metrics ==\n');
            fprintf(fid,'Time: %.3f ms | Goodput: %.1f kbps\n', total_time_s*1e3, goodput_bps/1e3);
            fprintf(fid,'A bytes=%d | delay ms mean/med/p95=%.3f/%.3f/%.3f\n', A_bytes, da(1), da(2), da(3));
            fprintf(fid,'B bytes=%d | delay ms mean/med/p95=%.3f/%.3f/%.3f\n', B_bytes, db(1), db(2), db(3));
            fprintf(fid,'Busy=%d | Idle=%d | NAV(A)=%d | NAV(B)=%d\n', ...
                Metrics.air_busy_slots, Metrics.idle_slots, Metrics.nav_hold_slots.A, Metrics.nav_hold_slots.B);
            fprintf(fid,'FalseIdle A/B=%d/%d | FalseBusy A/B=%d/%d\n', ...
                Metrics.false_idle.A, Metrics.false_idle.B, Metrics.false_busy.A, Metrics.false_busy.B);
            fprintf(fid,'RTS tx=%d ok=%d col=%d | CTS tx=%d ok=%d col=%d | DATA tx=%d ok=%d col=%d | ACK tx=%d ok=%d col=%d\n', ...
                Metrics.frames.RTS.tx, Metrics.frames.RTS.ok, Metrics.frames.RTS.collided, ...
                Metrics.frames.CTS.tx, Metrics.frames.CTS.ok, Metrics.frames.CTS.collided, ...
                Metrics.frames.DATA.tx, Metrics.frames.DATA.ok, Metrics.frames.DATA.collided, ...
                Metrics.frames.ACK.tx, Metrics.frames.ACK.ok, Metrics.frames.ACK.collided);
            
            % CSV for analysis
            T = table( ...
                total_time_s, goodput_bps, ...
                A_bytes, B_bytes, ...
                Metrics.air_busy_slots, Metrics.idle_slots, ...
                Metrics.nav_hold_slots.A, Metrics.nav_hold_slots.B, ...
                Metrics.false_idle.A, Metrics.false_idle.B, ...
                Metrics.false_busy.A, Metrics.false_busy.B, ...
                Metrics.frames.RTS.tx, Metrics.frames.RTS.ok, Metrics.frames.RTS.collided, ...
                Metrics.frames.CTS.tx, Metrics.frames.CTS.ok, Metrics.frames.CTS.collided, ...
                Metrics.frames.DATA.tx, Metrics.frames.DATA.ok, Metrics.frames.DATA.collided, ...
                Metrics.frames.ACK.tx, Metrics.frames.ACK.ok, Metrics.frames.ACK.collided, ...
                Metrics.cts_timeouts.A, Metrics.cts_timeouts.B, ...
                Metrics.ack_timeouts.A, Metrics.ack_timeouts.B, ...
                Metrics.retries_total.A, Metrics.retries_total.B, ...
                Metrics.drops.A, Metrics.drops.B, ...
                J_overlap, gpA_ov, gpB_ov, ...
                'VariableNames', {'time_s','goodput_bps', ...
                  'A_bytes','B_bytes','busy_slots','idle_slots','navA','navB', ...
                  'falseIdleA','falseIdleB','falseBusyA','falseBusyB', ...
                  'rts_tx','rts_ok','rts_col','cts_tx','cts_ok','cts_col', ...
                  'data_tx','data_ok','data_col','ack_tx','ack_ok','ack_col', ...
                  'cts_to_A','cts_to_B','ack_to_A','ack_to_B','retries_A','retries_B','drops_A','drops_B', ...
                  'J_overlap', 'gpA_overlap_bps', 'gpB_overlap_bps'} );
            writetable(T, fullfile(outdir,'metrics_summary.csv'));
            
            if ~isempty(Metrics.delays_slots.A), writematrix(Metrics.delays_slots.A'*SlotTime*1e3, fullfile(outdir,'delays_A_ms.csv')); end
            if ~isempty(Metrics.delays_slots.B), writematrix(Metrics.delays_slots.B'*SlotTime*1e3, fullfile(outdir,'delays_B_ms.csv')); end
            if ~isempty(Metrics.delays_slots_drop.A)
                writematrix(Metrics.delays_slots_drop.A'*SlotTime*1e3, fullfile(outdir,'delays_A_drop_ms.csv'));
            end
            if ~isempty(Metrics.delays_slots_drop.B)
                writematrix(Metrics.delays_slots_drop.B'*SlotTime*1e3, fullfile(outdir,'delays_B_drop_ms.csv'));
            end

            
            % CW trace export: columns = [slot_index, CW_A, CW_B]
            cw_slots = (0: numel(Metrics.CW_trace.A)-1).';
            cw_mat   = [cw_slots, Metrics.CW_trace.A(:), Metrics.CW_trace.B(:)];
            writematrix(cw_mat, fullfile(outdir,'cw_trace.csv'));

            A_pkts_ok = floor(Metrics.succ_bytes.A / PHY.A.MTU);
            B_pkts_ok = floor(Metrics.succ_bytes.B / PHY.B.MTU);
            
            fprintf(fid,'== Summary ==\nA=%d bytes (%d pkts ok), B=%d bytes (%d pkts ok)\nTotal slots: %d\n', ...
                Metrics.succ_bytes.A, A_pkts_ok, ...
                Metrics.succ_bytes.B, B_pkts_ok, Metrics.slots_total);
            break;
        end

        slot = slot + 1;
    end

    fclose(fid);
end