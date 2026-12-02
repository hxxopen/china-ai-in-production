package diskusage

import "testing"

func TestApplyUsageWarning(t *testing.T) {
	high := ApplyUsageWarning(Volume{PercentUsed: 90, Available: true})
	if !high.Warning || high.WarningReason == "" {
		t.Fatalf("90%% available volume = %+v, want warning", high)
	}

	over := ApplyUsageWarning(Volume{PercentUsed: 95.5, Available: true})
	if !over.Warning || over.WarningReason == "" {
		t.Fatalf("95.5%% available volume = %+v, want warning", over)
	}

	low := ApplyUsageWarning(Volume{PercentUsed: 89.9, Available: true})
	if low.Warning || low.WarningReason != "" {
		t.Fatalf("89.9%% volume = %+v, want no warning", low)
	}

	unavailable := ApplyUsageWarning(Volume{PercentUsed: 99, Available: false, Error: "unreachable"})
	if unavailable.Warning || unavailable.WarningReason != "" {
		t.Fatalf("unavailable volume = %+v, want no warning", unavailable)
	}
}
