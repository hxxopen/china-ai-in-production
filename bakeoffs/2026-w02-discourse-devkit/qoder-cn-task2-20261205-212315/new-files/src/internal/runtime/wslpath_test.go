package runtime

import "testing"

func TestWSLPathPairRoundTrip(t *testing.T) {
	const distro = "Ubuntu-24.04"

	for _, linuxPath := range []string{
		"/home/dev/hxxwork",
		"/root/.local/share/hxxDiscourseDevKit",
		"/home/dev/space dir",
	} {
		got, err := ToWSLPath(WSLUNCPath(distro, linuxPath))
		if err != nil {
			t.Errorf("ToWSLPath(WSLUNCPath(%q)) error: %v", linuxPath, err)
			continue
		}
		if got != linuxPath {
			t.Errorf("ToWSLPath(WSLUNCPath(%q)) = %q", linuxPath, got)
		}
	}

	cases := []struct {
		hostPath string
		want     string
	}{
		{`\\wsl.localhost\Ubuntu-24.04\home\dev\hxxwork`, `\\wsl.localhost\Ubuntu-24.04\home\dev\hxxwork`},
		{`\\wsl$\Ubuntu-24.04\home\dev\hxxwork`, `\\wsl.localhost\Ubuntu-24.04\home\dev\hxxwork`},
		{`C:\Users\dev\hxxwork`, `\\wsl.localhost\Ubuntu-24.04\mnt\c\Users\dev\hxxwork`},
	}
	for _, test := range cases {
		linuxPath, err := ToWSLPath(test.hostPath)
		if err != nil {
			t.Errorf("ToWSLPath(%q) error: %v", test.hostPath, err)
			continue
		}
		if got := WSLUNCPath(distro, linuxPath); got != test.want {
			t.Errorf("WSLUNCPath(%q, ToWSLPath(%q)) = %q, want %q", distro, test.hostPath, got, test.want)
		}
	}
}

func TestWSLUNCPathNormalizesInput(t *testing.T) {
	const distro = "Ubuntu-24.04"
	const want = `\\wsl.localhost\Ubuntu-24.04\home\dev\hxxwork`
	for _, linuxPath := range []string{
		"/home/dev/hxxwork",
		`\home\dev\hxxwork`,
		"home/dev/hxxwork",
		"//home/dev/hxxwork",
	} {
		if got := WSLUNCPath(distro, linuxPath); got != want {
			t.Errorf("WSLUNCPath(%q) = %q, want %q", linuxPath, got, want)
		}
	}
}
