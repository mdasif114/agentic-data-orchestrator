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



**1. What is the difference between an array and a slice in Go?**

An array has a fixed length that is part of its type. A slice represents a variable length segment of an underlying array and can grow dynamically using `append()`.

**2. What is the difference between slice length and capacity?**

Length is the number of accessible elements in a slice. Capacity is the number of elements the slice can extend to within its underlying array before requiring additional storage.

**3. Why do we preallocate slice capacity?**

When the expected number of elements is known, preallocating capacity reduces unnecessary memory allocations and copying of elements when using `append()`.

Example: `make([]models.Location, 0, len(data.Results))`

**4. What is a sentinel error in Go?**

A sentinel error is a predefined error value that represents a recognizable error condition. Callers can identify it using `errors.Is()`, even when the original error is wrapped with additional context using `%w`.

Example: `var ErrLocationNotFound = errors.New("location not found")`

**5. Why should we avoid selecting the first geocoding result automatically?**

Multiple geographical locations can share the same name. Automatically selecting the first result may produce accurate weather information for the wrong location.

Explicit location selection or additional country filtering reduces ambiguity and improves the reliability of agent tool execution.

**6. Why can't geocoding and weather API requests initially execute concurrently?**

The weather API requires geographical coordinates produced by the geocoding API. This creates a data dependency between the two operations.

Geocoding must complete successfully before weather retrieval can begin. In agentic AI, this is known as a tool execution dependency.

**7. Why can the geocoding client access functions declared in weather.go?**

Both files belong to the same Go package. Go controls visibility at the package level rather than the file level.

Unexported functions, constants and variables can be accessed by other files belonging to the same package.

**8. Why separate run() from main()?**

Separating application execution from process termination improves maintainability and error handling.

The `log.Fatal()` function calls `os.Exit(1)`, which does not execute pending deferred functions.

By returning errors from `run()` and handling them inside `main()`, deferred cleanup operations within `run()` execute before the application terminates.