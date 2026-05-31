export type Mode = "subtext_lens" | "brevity_bridge";

export type StreamState = "idle" | "streaming" | "done" | "error";

export type PrimaryEmotion =
  | "joy"
  | "sadness"
  | "anger"
  | "fear"
  | "surprise"
  | "disgust"
  | "neutral"
  | "anxiety";

export type UnderlyingNeed =
  | "reassurance"
  | "space"
  | "acknowledgment"
  | "clarity"
  | "connection";

export interface Telemetry {
  primary_emotion: PrimaryEmotion;
  urgency: number;
  passive_aggression_score: number;
  underlying_need: UnderlyingNeed;
  safety_flag: boolean;
  safety_reason: string | null;
  confidence: number;
}

export interface TokenEvent {
  delta: string;
}

export interface DoneEvent {
  translation_id: string;
}

export interface ErrorEvent {
  message: string;
}

export type SSEEventName = "telemetry" | "token" | "done" | "error";

export type TranslateSSEEvent =
  | { type: "telemetry"; data: Telemetry }
  | { type: "token"; data: TokenEvent }
  | { type: "done"; data: DoneEvent }
  | { type: "error"; data: ErrorEvent };

export interface ParsedSSEEventLegacy<T = unknown> {
  event: SSEEventName | string;
  data: T;
}

export interface RateLimitErrorResponse {
  error?: string;
  message: string;
  retry_after?: number;
  retry_after_seconds?: number;
}

export interface ApiErrorResponse {
  error?: string;
  message: string;
}

export interface UseTranslateStream {
  state: StreamState;
  telemetry: Telemetry | null;
  translation: string;
  error: string | null;
  analyze: (input: string, mode: Mode) => Promise<void>;
  reset: () => void;
}

export interface HistoryItem {
  id: string;
  mode: Mode;
  input_text: string;
  output_text: string | null;
  telemetry: Telemetry;
  safety_flag: boolean;
  created_at: string;
}
