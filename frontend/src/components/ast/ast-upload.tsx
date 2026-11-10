"use client";

import * as React from "react";
import { UploadCloud, FileText, CheckCircle2, AlertCircle, RefreshCw, Key, ChevronDown, ChevronUp } from "lucide-react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { apiClient, ApiError } from "@/lib/api/client";
import { ASTIngestionJob, Laboratory } from "@/types/api";

interface ASTUploadProps {
  laboratories: Laboratory[];
  selectedLabId: string | null;
  onJobCreated?: (job: ASTIngestionJob) => void;
}

export function ASTUpload({
  laboratories,
  selectedLabId,
  onJobCreated,
}: ASTUploadProps) {
  const [customLabId, setCustomLabId] = React.useState<string | null>(null);
  const labId = customLabId || selectedLabId || laboratories[0]?.id || "";

  const [file, setFile] = React.useState<File | null>(null);
  const [isDragging, setIsDragging] = React.useState(false);
  const [idempotencyKey, setIdempotencyKey] = React.useState<string>(() => crypto.randomUUID());
  const [useIdempotency, setUseIdempotency] = React.useState(true);

  const [isSubmitting, setIsSubmitting] = React.useState(false);
  const [errorMessage, setErrorMessage] = React.useState<string | null>(null);
  const [completedJob, setCompletedJob] = React.useState<ASTIngestionJob | null>(null);
  const [showErrorRows, setShowErrorRows] = React.useState(true);

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => {
    setIsDragging(false);
  };

  const validateAndSelectFile = (candidate: File) => {
    setErrorMessage(null);
    setCompletedJob(null);

    const ext = candidate.name.toLowerCase();
    if (!ext.endsWith(".csv") && !ext.endsWith(".json")) {
      setErrorMessage("Unsupported file format. Please upload a .csv or .json file.");
      return;
    }

    if (candidate.size > 25 * 1024 * 1024) {
      setErrorMessage("File exceeds 25 MB upload limit. Please split the batch into smaller files.");
      return;
    }

    setFile(candidate);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      validateAndSelectFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileInput = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      validateAndSelectFile(e.target.files[0]);
    }
  };

  const regenerateIdempotencyKey = () => {
    setIdempotencyKey(crypto.randomUUID());
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setErrorMessage("Please select a valid CSV or JSON file.");
      return;
    }
    if (!labId) {
      setErrorMessage("Please designate the target laboratory facility.");
      return;
    }

    setIsSubmitting(true);
    setErrorMessage(null);
    setCompletedJob(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("laboratory_id", labId);

      const headers: Record<string, string> = {};
      if (useIdempotency && idempotencyKey) {
        headers["Idempotency-Key"] = idempotencyKey;
      }

      const job = await apiClient.upload<ASTIngestionJob>(
        "/ast/observations/upload",
        formData,
        headers
      );

      setCompletedJob(job);
      onJobCreated?.(job);

      // Reset file and generate fresh idempotency key for subsequent uploads
      setFile(null);
      setIdempotencyKey(crypto.randomUUID());
    } catch (err: unknown) {
      if (err instanceof ApiError) {
        if (typeof err.detail === "string") {
          setErrorMessage(err.detail);
        } else {
          setErrorMessage(`Ingestion failed with status ${err.status}`);
        }
      } else if (err instanceof Error) {
        setErrorMessage(err.message || "Network error during AST upload.");
      } else {
        setErrorMessage("An unexpected upload failure occurred.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-base font-semibold">AST Dataset Ingestion</CardTitle>
              <CardDescription className="text-xs">
                Upload raw AST isolate records in CSV or JSON format with row-level validation and deduplication.
              </CardDescription>
            </div>
            <Badge variant="outline" className="font-mono text-[10px]">
              POST /api/v1/ast/observations/upload
            </Badge>
          </div>
        </CardHeader>

        <form onSubmit={handleSubmit}>
          <CardContent className="space-y-4">
            {/* Laboratory Selector */}
            <div className="space-y-1.5">
              <label htmlFor="upload-lab-select" className="text-xs font-medium text-foreground">
                Target Facility
              </label>
              <select
                id="upload-lab-select"
                value={labId}
                onChange={(e) => setCustomLabId(e.target.value)}
                disabled={isSubmitting}
                className="h-9 w-full rounded-md border border-input bg-background px-3 py-1 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
              >
                <option value="" disabled>
                  Select authorized laboratory...
                </option>
                {laboratories.map((lab) => (
                  <option key={lab.id} value={lab.id}>
                    {lab.lab_code} — {lab.name} ({lab.facility_type})
                  </option>
                ))}
              </select>
            </div>

            {/* Drag and Drop Zone */}
            <div
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
              className={`relative flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 text-center transition-colors ${
                isDragging
                  ? "border-primary bg-primary/5"
                  : "border-border/80 hover:border-primary/50 bg-card/30"
              }`}
            >
              <UploadCloud className="h-10 w-10 text-primary/70 mb-2" />
              {file ? (
                <div className="flex items-center gap-2 text-xs font-semibold text-foreground">
                  <FileText className="h-4 w-4 text-primary" />
                  <span>{file.name}</span>
                  <span className="font-mono text-muted-foreground text-[11px]">
                    ({(file.size / 1024).toFixed(1)} KB)
                  </span>
                </div>
              ) : (
                <>
                  <p className="text-xs font-medium text-foreground">
                    Drag and drop your AST dataset here, or click to browse
                  </p>
                  <p className="text-[11px] text-muted-foreground mt-1">
                    Accepts standardized .CSV or .JSON files up to 25 MB
                  </p>
                </>
              )}

              <input
                id="file-upload"
                type="file"
                accept=".csv,.json,text/csv,application/json"
                onChange={handleFileInput}
                disabled={isSubmitting}
                className="absolute inset-0 cursor-pointer opacity-0"
              />
            </div>

            {/* Idempotency Key Configuration */}
            <div className="rounded-lg border border-border/80 bg-background/50 p-3 text-xs space-y-2">
              <div className="flex items-center justify-between">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={useIdempotency}
                    onChange={(e) => setUseIdempotency(e.target.checked)}
                    className="rounded border-input text-primary focus:ring-primary"
                  />
                  <span className="font-medium text-foreground">Enable Idempotent Ingestion Protection</span>
                </label>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={regenerateIdempotencyKey}
                  className="h-6 px-2 text-[11px] gap-1"
                >
                  <RefreshCw className="h-3 w-3" />
                  Regenerate
                </Button>
              </div>
              {useIdempotency && (
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Key className="h-3.5 w-3.5 shrink-0" />
                  <span className="font-mono text-[11px] truncate">{idempotencyKey}</span>
                </div>
              )}
            </div>

            {/* Error Message */}
            {errorMessage && (
              <div className="flex items-start gap-2.5 rounded-lg border border-destructive/30 bg-destructive/10 p-3 text-destructive text-xs">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{errorMessage}</span>
              </div>
            )}
          </CardContent>

          <CardFooter className="flex justify-between border-t border-border/50 pt-4">
            <span className="text-[11px] text-muted-foreground">
              Standard format: isolate_id, organism, antibiotic, collection_date, raw_phenotype
            </span>
            <Button type="submit" disabled={!file || !labId || isSubmitting} className="text-xs">
              {isSubmitting ? (
                <>
                  <RefreshCw className="mr-2 h-3.5 w-3.5 animate-spin" />
                  Processing Ingestion...
                </>
              ) : (
                "Ingest AST Observations"
              )}
            </Button>
          </CardFooter>
        </form>
      </Card>

      {/* Upload Feedback / Completed Job Report */}
      {completedJob && (
        <Card className="border-border">
          <CardHeader className="pb-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                <CardTitle className="text-sm font-semibold">
                  Ingestion Job Completed ({completedJob.status})
                </CardTitle>
              </div>
              <Badge variant="outline" className="font-mono text-xs">
                Job ID: {completedJob.id.slice(0, 8)}...
              </Badge>
            </div>
            <CardDescription className="text-xs">
              Source file: {completedJob.source_filename} ({completedJob.source_format})
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Summary Counters */}
            <div className="grid grid-cols-3 gap-3 text-center">
              <div className="rounded-lg border border-border bg-card/40 p-3">
                <span className="text-xs text-muted-foreground">Total Rows Parsed</span>
                <p className="text-xl font-bold font-mono text-foreground">{completedJob.total_rows}</p>
              </div>
              <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3">
                <span className="text-xs text-emerald-600 dark:text-emerald-400 font-medium">Accepted & Ingested</span>
                <p className="text-xl font-bold font-mono text-emerald-600 dark:text-emerald-400">
                  {completedJob.accepted_rows}
                </p>
              </div>
              <div className="rounded-lg border border-rose-500/20 bg-rose-500/5 p-3">
                <span className="text-xs text-rose-600 dark:text-rose-400 font-medium">Validation Rejected</span>
                <p className="text-xl font-bold font-mono text-rose-600 dark:text-rose-400">
                  {completedJob.rejected_rows}
                </p>
              </div>
            </div>

            {/* Row-Level Validation Errors Detail */}
            {completedJob.validation_errors && completedJob.validation_errors.length > 0 && (
              <div className="rounded-lg border border-border p-3 space-y-2">
                <div
                  className="flex items-center justify-between cursor-pointer"
                  onClick={() => setShowErrorRows(!showErrorRows)}
                >
                  <div className="flex items-center gap-2">
                    <AlertCircle className="h-4 w-4 text-rose-500" />
                    <span className="text-xs font-semibold text-foreground">
                      Rejected Rows Feedback ({completedJob.validation_errors.length})
                    </span>
                  </div>
                  <Button variant="ghost" size="sm" className="h-6 w-6 p-0">
                    {showErrorRows ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                  </Button>
                </div>

                {showErrorRows && (
                  <div className="max-h-60 overflow-y-auto rounded border border-border text-xs mt-2">
                    <table className="w-full text-left">
                      <thead className="bg-muted/50 text-[11px] text-muted-foreground font-semibold sticky top-0">
                        <tr>
                          <th className="p-2">Row</th>
                          <th className="p-2">Isolate ID</th>
                          <th className="p-2">Field</th>
                          <th className="p-2">Rejection Reason</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-border">
                        {completedJob.validation_errors.map((err, i) => (
                          <tr key={i} className="hover:bg-accent/40 text-[11px]">
                            <td className="p-2 font-mono font-bold text-foreground">#{err.row_index}</td>
                            <td className="p-2 font-mono text-muted-foreground">{err.isolate_id || "—"}</td>
                            <td className="p-2 font-semibold text-rose-600 dark:text-rose-400">{err.field || "General"}</td>
                            <td className="p-2 text-muted-foreground">{err.rejection_reason || "Validation failed"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

