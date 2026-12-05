package runtime

import (
	"fmt"
	"path"
	"strings"
)

// Windows reaches paths inside a WSL distribution through these UNC prefixes.
// WSLUNCPath always builds the canonical form; ToWSLPath accepts both.
const wslUNCForm = `\\wsl.localhost\`

var wslUNCPrefixes = []string{wslUNCForm, `\\wsl$\`}

// ToWSLPath converts a Windows host path to its WSL2 mount path.
// Windows path syntax is parsed independently of GOOS so tests and
// cross-compiled tooling behave the same on Linux, macOS, and Windows.
// WSLUNCPath maps the other direction; both are built on wslUNCPrefixes.
func ToWSLPath(hostPath string) (string, error) {
	if strings.ContainsAny(hostPath, "\x00\r\n") {
		return "", fmt.Errorf("无法把 %q 映射为 WSL 路径: 路径包含控制字符", hostPath)
	}
	normalized := strings.ReplaceAll(hostPath, "/", `\`)
	for _, prefix := range wslUNCPrefixes {
		if strings.HasPrefix(normalized, prefix) {
			rest := strings.TrimPrefix(normalized, prefix)
			parts := strings.SplitN(rest, `\`, 2)
			if len(parts) != 2 || strings.Trim(parts[1], `\`) == "" {
				return "", fmt.Errorf("无法映射 WSL 路径 %q", hostPath)
			}
			return slashClean("/" + strings.ReplaceAll(parts[1], `\`, "/")), nil
		}
	}
	if len(normalized) >= 2 && normalized[1] == ':' && isDriveLetter(normalized[0]) {
		rest := ""
		if len(normalized) > 2 {
			rest = strings.TrimPrefix(normalized[2:], `\`)
		}
		return slashClean("/mnt/" + strings.ToLower(string(normalized[0])) + "/" + strings.ReplaceAll(rest, `\`, "/")), nil
	}
	if strings.HasPrefix(hostPath, "/") {
		// Use slash-oriented Clean so a Unix path stays stable on Windows.
		return slashClean(hostPath), nil
	}
	return "", fmt.Errorf("无法把 %q 映射为 WSL 路径", hostPath)
}

// WSLUNCPath maps a Linux absolute path inside distro to the Windows
// \\wsl.localhost UNC form. ToWSLPath maps it back.
func WSLUNCPath(distro, linuxPath string) string {
	relative := strings.TrimLeft(strings.ReplaceAll(linuxPath, `\`, "/"), "/")
	return wslUNCForm + distro + `\` + strings.ReplaceAll(relative, "/", `\`)
}

func isDriveLetter(c byte) bool {
	return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
}

func slashClean(p string) string {
	cleaned := path.Clean(p)
	if !strings.HasPrefix(cleaned, "/") {
		return "/" + cleaned
	}
	return cleaned
}
