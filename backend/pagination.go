package main

import "encoding/json"

// Legacy callers use arrays. An explicit page or size opts into a bounded
// response. The count and rows share a statement snapshot, even for empty pages.
func (r *request) page(query string, args ...any) json.RawMessage {
	if !r.Request.URL.Query().Has("page") && !r.Request.URL.Query().Has("size") {
		return r.list(query, args...)
	}
	page, size := number(r.DefaultQuery("page", "1")), number(r.DefaultQuery("size", "12"))
	require(page <= 2147483647 && size <= 50, 400, "页码或每页条数超出范围")
	return r.one("WITH matches AS MATERIALIZED ("+query+"), chunk AS (SELECT * FROM matches LIMIT ? OFFSET ?) SELECT (SELECT count(*) FROM matches) total,coalesce((SELECT json_agg(chunk) FROM chunk),'[]') items", append(args, size, (page-1)*size)...)
}
