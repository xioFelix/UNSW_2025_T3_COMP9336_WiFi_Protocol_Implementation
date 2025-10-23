function runSim()
    % Runner for mac.macSimulationWithMetric()
    % - Inputs  : <project_root>/data/
    % - Outputs : <project_root>/output/out_<tag>/
    
    %% locate project root and add paths
    thisFile = mfilename('fullpath');                 % .../mac_project/script/runSim.m
    projRoot = fileparts(fileparts(thisFile));        % .../mac_project
    addpath(projRoot);                                % make +mac visible
    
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
    
    %% build cfg
    cfg = struct();

    cfg.tag        = 'Asymmetry';
    cfg.outputRoot = outRoot;
    cfg.logFileName = 'log.txt';
    cfg.rngSeed    = 99;

    % Time base (units: seconds / slots are derived via ceil)
    cfg.slotTime_s  = 9e-6;
    cfg.SIFS_s      = 16e-6;
    cfg.DIFS_extra  = 2;

    % Retry & contention window
    cfg.retryLimit  = 4;
    cfg.CWmin       = 15;
    cfg.CWmax       = 1023;

    % PHY/WLAN configs
    cfg.ChannelBandwidth = 'CBW20';
    cfg.MCS_ctrl         = 0;

    % MAC header / FCS lengths (bytes)
    cfg.macHdrLen_bytes  = 36;
    cfg.fcsLen_bytes     = 4;

    % Addresses
    cfg.addr = struct();
    cfg.addr.A = '0011223344AA';
    cfg.addr.B = '0011223344BB';
    cfg.addr.C = 'AABBCCDDEEFF';
    
    % per-STA payload settings
    cfg.A = struct('file', fileA, 'MTU', 400, 'MCS_data', 3);
    cfg.B = struct('file', fileB, 'MTU', 200, 'MCS_data', 3);
    
    % link/overhearing probabilities
    P = struct();
    P.C.A.RTS  = 0.9;  P.C.A.DATA = 0.8;   % C decodes A's RTS/DATA
    P.C.B.RTS  = 0.9;  P.C.B.DATA = 0.9;   % C decodes B's RTS/DATA
    
    P.A.B.RTS  = 0.9;  P.A.B.DATA = 0.9;   % A overhears B (sets NAV at A)
    P.B.A.RTS  = 0.5;  P.B.A.DATA = 0.5;   % B overhears A (sets NAV at B)
    
    P.A.C.CTS_self = 1;  P.A.C.CTS_side = 0.9;  % A decodes CTS to A / overhears CTS to B
    P.B.C.CTS_self = 1;  P.B.C.CTS_side = 0.9;  % B decodes CTS to B / overhears CTS to A
    
    P.A.C.ACK_self = 1;  P.A.C.ACK_side = 0.9;  % A decodes ACK to A / overhears ACK to B
    P.B.C.ACK_self = 1;  P.B.C.ACK_side = 0.9;  % B decodes ACK to B / overhears ACK to A
    
    cfg.P = P;
    
    % sensing probability \ energy detection probabilities (gate for overhearing / NAV)
    cfg.P_sense = struct('A', 0.9, 'B', 0.9);
    
    %% run
    mac.macSimulationWithMetric(cfg);
    fprintf('Done. Results at: %s\n', fullfile(outRoot, ['out_' cfg.tag]));
end