function [J_overlap, gpA_ov, gpB_ov] = calOverlapFairness(Metrics, SlotTime)

    t_start = min(Metrics.first_active_slot.A, Metrics.first_active_slot.B);
    t_end   = min(Metrics.finish_slot.A,       Metrics.finish_slot.B);

    if isinf(t_start) || isinf(t_end) || t_end <= t_start
        J_overlap = NaN; gpA_ov = NaN; gpB_ov = NaN;
        return;
    end

    A_bytes_ov = 0;
    B_bytes_ov = 0;

    A_log = Metrics.succ_log.A;
    if ~isempty(A_log)
        idxA = (A_log(:,1) >= t_start) & (A_log(:,1) <= t_end);
        A_bytes_ov = sum(A_log(idxA, 2));
    end

    B_log = Metrics.succ_log.B;
    if ~isempty(B_log)
        idxB = (B_log(:,1) >= t_start) & (B_log(:,1) <= t_end);
        B_bytes_ov = sum(B_log(idxB, 2));
    end

    time_ov_s = (t_end - t_start) * SlotTime;
    denom     = max(time_ov_s, eps);

    gpA_ov = 8 * A_bytes_ov / denom;
    gpB_ov = 8 * B_bytes_ov / denom;

    x = [gpA_ov, gpB_ov];
    J_overlap = (sum(x)^2) / (2*sum(x.^2) + eps);
end