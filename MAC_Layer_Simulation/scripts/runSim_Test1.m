function runSim_Test1()
    % Runner for Test 1 (Baseline) - Perfect channel, symmetric configuration
    % Based on Table 1 from assignment PDF (Page 12)

    %% locate project root and add paths
    thisFile = mfilename('fullpath');
    projRoot = fileparts(fileparts(thisFile));
    addpath(projRoot);

    %% IO roots
    dataRoot = fullfile(projRoot, 'data');
    outRoot  = fullfile(projRoot, 'output');
    if ~exist(outRoot,'dir'),  mkdir(outRoot); end
    if ~exist(dataRoot,'dir'), error('Input data folder not found: %s', dataRoot); end

    %% choose input files
    fileA = fullfile(dataRoot, 'test.txt');
    fileB = fullfile(dataRoot, 'test.txt');
    for f = {fileA,fileB}
        if ~exist(f{1},'file'), error('Input file not found: %s', f{1}); end
    end

    %% build cfg for Test 1 (Baseline)
    cfg = struct();

    cfg.tag        = 'Baseline';  % Changed from 'Asymmetry'
    cfg.outputRoot = outRoot;
    cfg.logFileName = 'log.txt';
    cfg.rngSeed    = 42;  % Same as specified in Table 1

    % Time base (same as Test 2)
    cfg.slotTime_s  = 9e-6;
    cfg.SIFS_s      = 16e-6;
    cfg.DIFS_extra  = 2;

    % Retry & contention window (same)
    cfg.retryLimit  = 4;
    cfg.CWmin       = 15;
    cfg.CWmax       = 1023;

    % PHY/WLAN configs (same)
    cfg.ChannelBandwidth = 'CBW20';
    cfg.MCS_ctrl         = 0;

    % MAC header / FCS lengths (same)
    cfg.macHdrLen_bytes  = 36;
    cfg.fcsLen_bytes     = 4;

    % Addresses (same)
    cfg.addr = struct();
    cfg.addr.A = '0011223344AA';
    cfg.addr.B = '0011223344BB';
    cfg.addr.C = 'AABBCCDDEEFF';

    % per-STA payload settings - SYMMETRIC for Test 1
    cfg.A = struct('file', fileA, 'MTU', 200, 'MCS_data', 3);  % 200 bytes (not 400)
    cfg.B = struct('file', fileB, 'MTU', 200, 'MCS_data', 3);  % 200 bytes

    % link/overhearing probabilities - PERFECT CHANNEL (all 1.0)
    P = struct();
    P.C.A.RTS  = 1.0;  P.C.A.DATA = 1.0;   % Perfect
    P.C.B.RTS  = 1.0;  P.C.B.DATA = 1.0;   % Perfect

    P.A.B.RTS  = 1.0;  P.A.B.DATA = 1.0;   % Perfect
    P.B.A.RTS  = 1.0;  P.B.A.DATA = 1.0;   % Perfect

    P.A.C.CTS_self = 1.0;  P.A.C.CTS_side = 1.0;  % Perfect
    P.B.C.CTS_self = 1.0;  P.B.C.CTS_side = 1.0;  % Perfect

    P.A.C.ACK_self = 1.0;  P.A.C.ACK_side = 1.0;  % Perfect
    P.B.C.ACK_self = 1.0;  P.B.C.ACK_side = 1.0;  % Perfect

    cfg.P = P;

    % sensing probability - PERFECT (1.0)
    cfg.P_sense = struct('A', 1.0, 'B', 1.0);

    %% run
    fprintf('Running Test 1 (Baseline): Symmetric MTU=200, Perfect Channel\n');
    fprintf('============================================================\n');
    mac.macSimulationWithMetric(cfg);
    fprintf('\nDone. Results saved to: %s\n', fullfile(outRoot, ['out_' cfg.tag]));

    % Display summary
    summaryFile = fullfile(outRoot, ['out_' cfg.tag], 'metrics_summary.csv');
    if exist(summaryFile, 'file')
        fprintf('\n--- Test 1 Summary ---\n');
        data = readtable(summaryFile);
        fprintf('Goodput: %.2f Mbps\n', data.goodput_bps / 1e6);
        fprintf('Jain''s Fairness Index: %.3f\n', data.J_overlap);
        fprintf('Station A: %d bytes\n', data.A_bytes);
        fprintf('Station B: %d bytes\n', data.B_bytes);
        fprintf('Retries: A=%d, B=%d | Drops: A=%d, B=%d\n', ...
                data.retries_A, data.retries_B, data.drops_A, data.drops_B);
    end
end
