function t = txTimeFromWaveformBytes(cfg, psdu_bytes)

    psdu_bits = int8(de2bi(psdu_bytes(:), 8, 'left-msb').');
    psdu_bits = psdu_bits(:);
    
    wave = wlanWaveformGenerator(psdu_bits, cfg);
    fs = wlanSampleRate(cfg);
    t  = size(wave,1) / fs;
end