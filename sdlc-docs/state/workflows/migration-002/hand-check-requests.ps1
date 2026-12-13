param([int]$Port, [string]$Out)
# Hand check: sends the request list to http://localhost:$Port with curl.exe and writes status line + selected headers + body.
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$base = "http://localhost:$Port"
$tmp = Join-Path $env:TEMP "hc\body.json"
$script:lines = New-Object System.Collections.Generic.List[string]
$drop = '^(Date|Keep-Alive|Connection|Transfer-Encoding):'
function Req([string]$name, [string]$method, [string]$path, [object]$body = $null, [string[]]$hdr = @(), [bool]$ct = $true, [bool]$keepVary = $false) {
    $a = @('-s', '-i', '-m', '15', '-X', $method, "$base$path")
    if ($body -ne $null) {
        [IO.File]::WriteAllText($tmp, $body, (New-Object Text.UTF8Encoding($false)))
        $a += @('--data-binary', "@$tmp")
        if ($ct) { $a += @('-H', 'Content-Type: application/json') }
    }
    foreach ($h in $hdr) { $a += @('-H', $h) }
    $raw = & curl.exe @a
    $script:lines.Add("### $name :: $method $path")
    if ($body -ne $null) { $script:lines.Add("> body: $body") }
    foreach ($l in $raw) {
        if ($l -match $drop) { continue }
        if (-not $keepVary -and $l -match '^Vary:') { continue }
        $script:lines.Add(($l -replace '"timestamp":"[^"]*"','"timestamp":"<T>"'))
    }
    $script:lines.Add('')
}
$job = '{"technicianId":2,"customerName":"HC Co","startTime":"2031-05-01T09:00:00","endTime":"2031-05-01T10:00:00"}'
# ---- the 32-request list (same order as the first hand check) ----
Req 'T01 list technicians' GET '/api/technicians'
Req 'T02 technician 1' GET '/api/technicians/1'
Req 'T03 unknown technician' GET '/api/technicians/999'
Req 'T04 non-numeric id' GET '/api/technicians/abc'
Req 'T05 technician 1 jobs' GET '/api/technicians/1/jobs'
Req 'J01 book job' POST '/api/jobs' $job
Req 'J02 overlap' POST '/api/jobs' '{"technicianId":2,"customerName":"HC Co","startTime":"2031-05-01T09:30:00","endTime":"2031-05-01T10:30:00"}'
Req 'J03 missing fields' POST '/api/jobs' '{}'
Req 'J04 truncated JSON' POST '/api/jobs' '{"technicianId":2,'
Req 'J05 wrong type' POST '/api/jobs' '{"technicianId":"abc","customerName":"x","startTime":"2031-05-01T09:00:00","endTime":"2031-05-01T10:00:00"}'
Req 'J06 bad date text' POST '/api/jobs' '{"technicianId":2,"customerName":"x","startTime":"not-a-date","endTime":"2031-05-01T10:00:00"}'
Req 'J07 unknown technician' POST '/api/jobs' '{"technicianId":999,"customerName":"x","startTime":"2031-06-01T09:00:00","endTime":"2031-06-01T10:00:00"}'
Req 'J08 end before start' POST '/api/jobs' '{"technicianId":2,"customerName":"x","startTime":"2031-07-01T10:00:00","endTime":"2031-07-01T09:00:00"}'
Req 'P01 list parts' GET '/api/parts'
Req 'R01 reservations of job 1 (before)' GET '/api/jobs/1/reservations'
Req 'R02 reserve valid' POST '/api/jobs/1/reservations' '{"lines":[{"partId":1,"quantity":1}]}'
Req 'R03 reserve 2.0' POST '/api/jobs/1/reservations' '{"lines":[{"partId":1,"quantity":2.0}]}'
Req 'R04 reserve "2"' POST '/api/jobs/1/reservations' '{"lines":[{"partId":1,"quantity":"2"}]}'
Req 'R05 reserve 0' POST '/api/jobs/1/reservations' '{"lines":[{"partId":1,"quantity":0}]}'
Req 'R06 reserve 99999999999' POST '/api/jobs/1/reservations' '{"lines":[{"partId":1,"quantity":99999999999}]}'
Req 'R07 reserve empty lines' POST '/api/jobs/1/reservations' '{"lines":[]}'
Req 'R08 reserve unknown part' POST '/api/jobs/1/reservations' '{"lines":[{"partId":999,"quantity":1}]}'
Req 'R09 reserve unknown job' POST '/api/jobs/999/reservations' '{"lines":[{"partId":1,"quantity":1}]}'
Req 'R10 reservations of job 1 (after)' GET '/api/jobs/1/reservations'
Req 'S01 complete job 1' PATCH '/api/jobs/1/status' '{"status":"COMPLETED"}'
Req 'S02 second change' PATCH '/api/jobs/1/status' '{"status":"CANCELLED"}'
Req 'S03 BOGUS' PATCH '/api/jobs/2/status' '{"status":"BOGUS"}'
Req 'S04 numeric status 5' PATCH '/api/jobs/2/status' '{"status":5}'
Req 'S05 unknown job' PATCH '/api/jobs/999/status' '{"status":"COMPLETED"}'
Req 'T06 technician 1 jobs (final)' GET '/api/technicians/1/jobs'
Req 'T07 technician 2 jobs (final)' GET '/api/technicians/2/jobs'
# ---- RV-4: request-side Jackson default cases ----
Req 'X01 unknown property (job)' POST '/api/jobs' '{"technicianId":3,"customerName":"X","startTime":"2032-01-01T09:00:00","endTime":"2032-01-01T10:00:00","foo":1}'
Req 'X02 duplicate key (job)' POST '/api/jobs' '{"technicianId":3,"customerName":"A","customerName":"B","startTime":"2032-02-01T09:00:00","endTime":"2032-02-01T10:00:00"}'
Req 'X03 trailing text after JSON (job)' POST '/api/jobs' '{"technicianId":3,"customerName":"X","startTime":"2032-03-01T09:00:00","endTime":"2032-03-01T10:00:00"} xyz'
Req 'X04 trailing second object (job)' POST '/api/jobs' '{"technicianId":3,"customerName":"X","startTime":"2032-04-01T09:00:00","endTime":"2032-04-01T10:00:00"}{}'
Req 'X05 null technicianId (long)' POST '/api/jobs' '{"technicianId":null,"customerName":"X","startTime":"2032-05-01T09:00:00","endTime":"2032-05-01T10:00:00"}'
Req 'X06 null customerName' POST '/api/jobs' '{"technicianId":3,"customerName":null,"startTime":"2032-05-01T09:00:00","endTime":"2032-05-01T10:00:00"}'
Req 'X07 null startTime' POST '/api/jobs' '{"technicianId":3,"customerName":"X","startTime":null,"endTime":"2032-05-01T10:00:00"}'
Req 'X08 numeric string technicianId' POST '/api/jobs' '{"technicianId":"3","customerName":"X","startTime":"2032-06-01T09:00:00","endTime":"2032-06-01T10:00:00"}'
Req 'X09 decimal technicianId 3.0' POST '/api/jobs' '{"technicianId":3.0,"customerName":"X","startTime":"2032-07-01T09:00:00","endTime":"2032-07-01T10:00:00"}'
Req 'X10 empty POST body (job)' POST '/api/jobs' ''
Req 'X11 JSON null body (job)' POST '/api/jobs' 'null'
Req 'X12 reserve null partId (long)' POST '/api/jobs/1/reservations' '{"lines":[{"partId":null,"quantity":1}]}'
Req 'X13 reserve null quantity' POST '/api/jobs/1/reservations' '{"lines":[{"partId":1,"quantity":null}]}'
Req 'X14 reserve null lines' POST '/api/jobs/1/reservations' '{"lines":null}'
Req 'X15 reserve numeric-string partId' POST '/api/jobs/2/reservations' '{"lines":[{"partId":"1","quantity":1}]}'
Req 'X16 reserve unknown property' POST '/api/jobs/2/reservations' '{"lines":[{"partId":1,"quantity":1,"foo":true}],"bar":1}'
Req 'X17 reserve duplicate key quantity' POST '/api/jobs/2/reservations' '{"lines":[{"partId":1,"quantity":1,"quantity":2}]}'
Req 'X18 reserve trailing text' POST '/api/jobs/2/reservations' '{"lines":[{"partId":1,"quantity":1}]} xyz'
Req 'X19 PATCH empty body' PATCH '/api/jobs/3/status' ''
Req 'X20 PATCH no body at all' PATCH '/api/jobs/3/status'
Req 'X21 PATCH {}' PATCH '/api/jobs/3/status' '{}'
Req 'X22 PATCH status null' PATCH '/api/jobs/3/status' '{"status":null}'
Req 'X23 PATCH unknown property' PATCH '/api/jobs/3/status' '{"status":"CANCELLED","foo":1}'
Req 'X24 PATCH duplicate status key' PATCH '/api/jobs/2/status' '{"status":"BOGUS","status":"COMPLETED"}'
Req 'X25 PATCH wrong content type' PATCH '/api/jobs/3/status' '{"status":"COMPLETED"}' @() $false
# ---- RV-3: CORS (Vary kept) ----
Req 'C01 GET with allowed Origin' GET '/api/technicians' $null @('Origin: http://localhost:4200') $true $true
Req 'C02 preflight POST /api/jobs, allowed Origin' OPTIONS '/api/jobs' $null @('Origin: http://localhost:4200', 'Access-Control-Request-Method: POST', 'Access-Control-Request-Headers: content-type') $true $true
Req 'C03 GET with other Origin' GET '/api/technicians' $null @('Origin: http://evil.example') $true $true
Req 'C04 preflight POST, other Origin' OPTIONS '/api/jobs' $null @('Origin: http://evil.example', 'Access-Control-Request-Method: POST') $true $true
Req 'C05 preflight PATCH, allowed Origin' OPTIONS '/api/jobs/1/status' $null @('Origin: http://localhost:4200', 'Access-Control-Request-Method: PATCH') $true $true
Req 'C06 preflight GET /api/parts, allowed Origin' OPTIONS '/api/parts' $null @('Origin: http://localhost:4200', 'Access-Control-Request-Method: GET') $true $true
Req 'C07 POST with allowed Origin (no body match, 400 expected)' POST '/api/jobs' '{}' @('Origin: http://localhost:4200') $true $true
[IO.File]::WriteAllLines($Out, $script:lines)
"$($script:lines.Count) lines written"


