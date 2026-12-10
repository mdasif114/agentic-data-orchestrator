# Questions and Answers

## Weather API

### 1. Why do we use pointers in the provider response model?

**Answer:** Pointers distinguish legitimate zero values from missing or `null` JSON fields.

### 2. Why reuse an `http.Client`?

**Answer:** It supports concurrent use and allows the underlying transport to reuse network connections.

### 3. What is the difference between context cancellation and an HTTP timeout?

**Answer:** A context allows the caller to cancel an operation or impose a deadline. An HTTP client timeout limits how long the HTTP operation can take.

### 4. Why separate `WeatherResult` from `weatherResponse`?

**Answer:** This isolates provider-specific contracts from the internal application contract.

### 5. Does an HTTP 500 response automatically produce an error from `http.Client.Do()`?

**Answer:** No. The application must inspect the HTTP status code explicitly.

### 6. Why use `httptest` rather than call the real API during unit testing?

**Answer:** It enables reproducible tests without relying on network availability or being affected by changing weather conditions and external rate limits.

### 7. Why don't we need an AI agent for this implementation?

**Answer:** The required operations are predictable and deterministic, so they can be implemented reliably in Go.

## Go Fundamentals and Application Structure

### 8. What is the difference between an array and a slice in Go?

**Answer:** An array has a fixed length that is part of its type. A slice represents a variable-length segment of an underlying array and can grow dynamically using `append()`.

### 9. What is the difference between slice length and capacity?

**Answer:** Length is the number of accessible elements in a slice. Capacity is the number of elements the slice can extend to within its underlying array before requiring additional storage.

### 10. Why do we preallocate slice capacity?

**Answer:** When the expected number of elements is known, preallocating capacity reduces unnecessary memory allocations and copying when using `append()`.

Example: `make([]models.Location, 0, len(data.Results))`

### 11. What is a sentinel error in Go?

**Answer:** A sentinel error is a predefined error value that represents a recognizable error condition. Callers can identify it using `errors.Is()`, even when the original error is wrapped with additional context using `%w`.

Example: `var ErrLocationNotFound = errors.New("location not found")`

### 12. Why should we avoid selecting the first geocoding result automatically?

**Answer:** Multiple geographical locations can share the same name. Automatically selecting the first result may provide accurate weather information for the wrong location. Explicit location selection or additional country filtering reduces ambiguity and improves the reliability of agent tool execution.

### 13. Why can't geocoding and weather API requests initially execute concurrently?

**Answer:** The weather API requires geographical coordinates produced by the geocoding API, creating a data dependency between the operations. Geocoding must complete successfully before weather retrieval can begin. In agentic AI, this is known as a tool execution dependency.

### 14. Why can the geocoding client access functions declared in `weather.go`?

**Answer:** Both files belong to the same Go package. Go controls visibility at the package level rather than the file level, so unexported functions, constants, and variables can be accessed by other files in that package.

### 15. Why separate `run()` from `main()`?

**Answer:** Separating application execution from process termination improves maintainability and error handling. The `log.Fatal()` function calls `os.Exit(1)`, which does not execute pending deferred functions. By returning errors from `run()` and handling them inside `main()`, deferred cleanup operations within `run()` execute before the application terminates.

## Day 3: Currency Conversion API

### 16. Why did you choose Frankfurter as the currency exchange provider?

**Answer:** Frankfurter provides a publicly accessible API for reference exchange rates without requiring an API key. It allows the application to retrieve real exchange rates while keeping infrastructure and dependencies minimal.

### 17. Why should an LLM not perform currency conversion?

**Answer:** Currency conversion is a deterministic mathematical operation. Using an LLM introduces unnecessary latency, cost, and potential calculation errors. The agent should select the appropriate tool, while Go retrieves the rate and performs the calculation.

### 18. Why is `float64` unsuitable for financial transaction processing?

**Answer:** Floating-point numbers cannot represent every decimal value precisely. Banking and accounting systems require decimal arithmetic or fixed-point representations with explicit rounding rules.

### 19. What is a sentinel error in Go?

**Answer:** A sentinel error is a predefined error value that represents a specific failure category. Callers can identify it using `errors.Is()`, even when additional context has been added through error wrapping.

### 20. Why use a pointer for the exchange rate in the provider response?

**Answer:** A pointer distinguishes a missing or `null` JSON field from an explicitly provided numeric value such as zero.

### 21. What is the difference between `RateDate` and `RetrievedAt`?

**Answer:** `RateDate` identifies the date associated with the provider's exchange rate. `RetrievedAt` identifies when the application retrieved the data. A recently retrieved response may contain an older exchange rate.

### 22. Why can currency conversion and weather retrieval execute concurrently?

**Answer:** They do not depend on each other's results. However, geocoding must complete before weather retrieval because the weather API requires geographic coordinates.

### 23. Why use `httptest.NewServer`?

**Answer:** It allows us to simulate external API responses locally, making tests deterministic, repeatable, and independent of network availability.

### 24. How do you protect the application from unexpectedly large API responses?

**Answer:** `io.LimitReader` restricts the number of response bytes read into memory, and responses that exceed the configured maximum are rejected.

### 25. What is the difference between currency code format validation and currency support validation?

**Answer:** Format validation checks whether the code consists of three uppercase ASCII letters. Support validation determines whether the external provider recognizes and supports that currency.

### 26. Why use `context.Context` for external API requests?

**Answer:** A context allows cancellation and deadlines to propagate through HTTP requests. This prevents unnecessary resource consumption when a request is cancelled or exceeds its execution deadline.

### 27. Why separate provider response structures from application models?

**Answer:** This separation prevents external API schema changes from directly affecting application consumers and allows the application to expose normalized, validated data.

### 28. How will an AI agent handle currency tool failures?

**Answer:** The agent will receive structured errors that distinguish invalid arguments from unavailable data and temporary provider failures. It can then correct arguments, request clarification, or apply an appropriate retry policy.