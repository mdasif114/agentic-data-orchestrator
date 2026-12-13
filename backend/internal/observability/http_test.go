package observability

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestCorrelatedServerAndProvider(t *testing.T) {
	provider := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.Write([]byte("ok")) }))
	defer provider.Close()
	h := Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		req, _ := http.NewRequestWithContext(r.Context(), "GET", provider.URL+"?secret=private", nil)
		res, err := (Transport{}).RoundTrip(req)
		if err != nil {
			t.Fatal(err)
		}
		res.Body.Close()
		w.Write([]byte("ok"))
	}))
	request := httptest.NewRequest("GET", "/health", nil)
	request.Header.Set("traceparent", "00-"+strings.Repeat("a", 32)+"-"+strings.Repeat("c", 16)+"-01")
	out := httptest.NewRecorder()
	h.ServeHTTP(out, request)
	var spans []span
	if err := json.Unmarshal([]byte(out.Header().Get("X-Execution-Span")), &spans); err != nil {
		t.Fatal(err)
	}
	if len(spans) != 2 || spans[0].TraceID != strings.Repeat("a", 32) || spans[1].ParentID != spans[0].SpanID {
		t.Fatal(spans)
	}
	if strings.Contains(out.Header().Get("X-Execution-Span"), "private") {
		t.Fatal("Query leaked")
	}
}
