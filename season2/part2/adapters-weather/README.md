# Weather forecast judge, packaged for the WEATHER_FORECAST family

The same weights as `../adapters/WEATHER_FORECAST_VERIFY.safetensors`. Only the `intent` field in the file header is changed, from
`WEATHER_FORECAST_VERIFY` to `WEATHER_FORECAST`, because the network takes registrations for this capability under the parent family.

Keccak-256: `0x32cbc983afc52336ace02bd38e626cda0857e324e58c09e263a5f0e204b44cae`

Results, stress tests and limits: the `WEATHER_FORECAST_VERIFY` rows of [../EVIDENCE.md](../EVIDENCE.md).
