# agentic-data-orchestrator
An agentic AI application that transforms natural language requests into dynamic workflows, orchestrates multiple external APIs, validates real world data and delivers contextual responses using Go, TypeScript, LangGraph, MCP and React.

Execute this curl to get weather data for Dublin, Ireland:
curl "https://api.open-meteo.com/v1/forecast?latitude=53.3498&longitude=-6.2603&current=temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code&timezone=GMT&temperature_unit=celsius&wind_speed_unit=kmh&forecast_days=1"

We get the weather response in JSON format which we can use to create model response classes.
{
"latitude": 53.34692,
"longitude": -6.2677307,
"generationtime_ms": 0.12183189392089844,
"utc_offset_seconds": 0,
"timezone": "GMT",
"timezone_abbreviation": "GMT",
"elevation": 11,
"current_units": {
"time": "iso8601",
"interval": "seconds",
"temperature_2m": "°C",
"relative_humidity_2m": "%",
"wind_speed_10m": "km/h",
"weather_code": "wmo code"
},
"current": {
"time": "2026-12-07T23:00",
"interval": 900,
"temperature_2m": 10.5,
"relative_humidity_2m": 77,
"wind_speed_10m": 9.4,
"weather_code": 3
}
}