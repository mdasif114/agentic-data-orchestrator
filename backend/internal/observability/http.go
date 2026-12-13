// Package observability records safe operational HTTP spans without provider payloads.
package observability

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"log/slog"
	"net/http"
	"regexp"
	"strings"
	"sync"
	"time"
)

type span struct {
	TraceID   string  `json:"trace_id"`
	SpanID    string  `json:"span_id"`
	ParentID  string  `json:"parent_span_id"`
	Operation string  `json:"operation"`
	Service   string  `json:"service"`
	StartedAt string  `json:"started_at"`
	Duration  float64 `json:"duration_ms"`
	Status    string  `json:"status"`
	Route     string  `json:"route"`
}
type trace struct {
	root     span
	mu       sync.Mutex
	children []span
}
type contextKey struct{}

var valid = regexp.MustCompile(`^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$`)

func id(n int) string {
	b := make([]byte, n)
	if _, err := rand.Read(b); err != nil {
		panic("random source unavailable")
	}
	return hex.EncodeToString(b)
}
func emit(s span) {
	attributes := []any{"service", s.Service, "operation", s.Operation, "trace_id", s.TraceID, "span_id", s.SpanID, "parent_span_id", s.ParentID, "status", s.Status, "duration_ms", s.Duration, "route", s.Route}
	if s.Status == "error" {
		slog.Error("execution", attributes...)
	} else {
		slog.Info("execution", attributes...)
	}
}

type recorder struct {
	header http.Header
	body   bytes.Buffer
	code   int
}

func (r *recorder) Header() http.Header { return r.header }
func (r *recorder) WriteHeader(code int) {
	if r.code == 0 {
		r.code = code
	}
}
func (r *recorder) Write(b []byte) (int, error) {
	if r.code == 0 {
		r.code = 200
	}
	return r.body.Write(b)
}
func Middleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		start := time.Now()
		tid, parent := id(16), ""
		m := valid.FindStringSubmatch(r.Header.Get("traceparent"))
		if len(m) == 3 && m[1] != strings.Repeat("0", 32) && m[2] != strings.Repeat("0", 16) {
			tid, parent = m[1], m[2]
		}
		route := "unknown"
		switch r.URL.Path {
		case "/health", "/api/v1/locations", "/api/v1/weather", "/api/v1/currency":
			route = r.URL.Path
		}
		t := &trace{root: span{TraceID: tid, SpanID: id(8), ParentID: parent, Operation: "http.server", Service: "backend", StartedAt: start.UTC().Format(time.RFC3339Nano), Route: route}}
		out := &recorder{header: make(http.Header)}
		next.ServeHTTP(out, r.WithContext(context.WithValue(r.Context(), contextKey{}, t)))
		if out.code == 0 {
			out.code = 200
		}
		t.root.Status = "success"
		if out.code >= 400 {
			t.root.Status = "error"
		}
		t.root.Duration = float64(time.Since(start).Microseconds()) / 1000
		for k, v := range out.header {
			w.Header()[k] = v
		}
		all := append([]span{t.root}, t.children...)
		data, _ := json.Marshal(all)
		w.Header().Set("X-Execution-Span", string(data))
		w.Header().Set("traceparent", "00-"+tid+"-"+t.root.SpanID+"-01")
		emit(t.root)
		w.WriteHeader(out.code)
		_, _ = w.Write(out.body.Bytes())
	})
}

// Transport measures the provider request until response headers arrive. No query or body is logged.
type Transport struct{ Base http.RoundTripper }

func (t Transport) RoundTrip(r *http.Request) (*http.Response, error) {
	base := t.Base
	if base == nil {
		base = http.DefaultTransport
	}
	state, _ := r.Context().Value(contextKey{}).(*trace)
	if state == nil {
		return base.RoundTrip(r)
	}
	start := time.Now()
	s := span{TraceID: state.root.TraceID, SpanID: id(8), ParentID: state.root.SpanID, Service: "backend", Operation: "http.provider_headers", StartedAt: start.UTC().Format(time.RFC3339Nano), Route: r.URL.Hostname(), Status: "success"}
	response, err := base.RoundTrip(r)
	if err != nil || response.StatusCode >= 400 {
		s.Status = "error"
	}
	s.Duration = float64(time.Since(start).Microseconds()) / 1000
	state.mu.Lock()
	if len(state.children) < 8 {
		state.children = append(state.children, s)
	}
	state.mu.Unlock()
	emit(s)
	return response, err
}
