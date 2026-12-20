-- Extra indexes that help when there are thousands of findings. The basic ones are already in schema.sql.
CREATE INDEX IF NOT EXISTS idx_findings_scan_severity ON findings(scan_id, severity);
CREATE INDEX IF NOT EXISTS idx_findings_scan_decision ON findings(scan_id, decision);
CREATE INDEX IF NOT EXISTS idx_scans_parent           ON scans(parent_scan_id);
