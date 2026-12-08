1. Why do we use pointers in the provider response model?
   To distinguish legitimate zero values from missing or null JSON fields.

2. Why reuse an http.Client?
   It supports concurrent usage and allows the underlying transport to reuse network connections.

3. What is the difference between context cancellation and an HTTP timeout?
    Context allows the caller to cancel an operation or impose a deadline. 
    An HTTP client timeout limits how long the HTTP operation can take.

4. Why separate WeatherResult from weatherResponse?
   To isolate provider specific contracts from our internal application contract.

5. Does HTTP 500 automatically produce an error from http.Client.Do()?
   No. The application must inspect the HTTP status code explicitly.

6. Why use httptest rather than call the real API during unit testing?
   To create reproducible tests without network availability, changing weather conditions or external rate limits.

7. Why don't we need an AI agent for today's implementation?
   The required operations are predictable, deterministic and can be implemented reliably in Go.