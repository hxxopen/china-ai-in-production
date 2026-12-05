package workspace

import (
	"context"
	"errors"
	"testing"
)

func TestValidateNameRejectsBlank(t *testing.T) {
	for _, name := range []string{" ", "  ", "　"} {
		if err := ValidateName(name); !(errors.Is(err, ErrValidation) || errors.Is(err, ErrInvalidName)) {
			t.Errorf("ValidateName(%q) = %v, want ErrValidation or ErrInvalidName", name, err)
		}
	}
}

func TestCreateRejectsBlankName(t *testing.T) {
	env := newTestEnv(t)
	if _, err := env.manager.Create(context.Background(), CreateRequest{Name: "  "}); !(errors.Is(err, ErrValidation) || errors.Is(err, ErrInvalidName)) {
		t.Fatalf("Create blank name error = %v, want ErrValidation or ErrInvalidName", err)
	}
}
