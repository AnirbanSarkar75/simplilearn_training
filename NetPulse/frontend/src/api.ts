import type { Device, DeviceCreate, DeviceStatus, DeviceSummary, DeviceType } from "./types";

export interface DeviceQuery {
  search?: string;
  status?: DeviceStatus;
  device_type?: DeviceType;
}

export class ApiError extends Error {
  readonly status: number | null;

  constructor(message: string, status: number | null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const JSON_HEADERS = { Accept: "application/json" };

function describeValidationItem(item: unknown): string | null {
  if (typeof item !== "object" || item === null) return null;
  const { loc, msg } = item as { loc?: unknown; msg?: unknown };
  if (typeof msg !== "string") return null;
  const field = Array.isArray(loc) ? loc[loc.length - 1] : undefined;
  return typeof field === "string" ? `${field}: ${msg}` : msg;
}

async function readErrorMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json();
    const detail = (body as { detail?: unknown } | null)?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      const messages = detail
        .map(describeValidationItem)
        .filter((text): text is string => text !== null);
      if (messages.length > 0) return messages.join("; ");
    }
  } catch {
    // Non-JSON error bodies fall through to the generic message.
  }
  return `Request failed with status ${response.status}.`;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, init);
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError(
      "Cannot reach the NetPulse API. Make sure FastAPI is running on port 8000.",
      null,
    );
  }
  if (!response.ok) {
    throw new ApiError(await readErrorMessage(response), response.status);
  }
  return (await response.json()) as T;
}

export function listDevices(query: DeviceQuery = {}, signal?: AbortSignal): Promise<Device[]> {
  const params = new URLSearchParams();
  if (query.search) params.set("search", query.search);
  if (query.status) params.set("status", query.status);
  if (query.device_type) params.set("device_type", query.device_type);
  const suffix = params.toString();
  return request<Device[]>(suffix ? `/devices?${suffix}` : "/devices", {
    headers: JSON_HEADERS,
    signal,
  });
}

export function getDeviceSummary(signal?: AbortSignal): Promise<DeviceSummary> {
  return request<DeviceSummary>("/devices/summary", { headers: JSON_HEADERS, signal });
}

export function createDevice(device: DeviceCreate): Promise<Device> {
  return request<Device>("/devices", {
    method: "POST",
    headers: { ...JSON_HEADERS, "Content-Type": "application/json" },
    body: JSON.stringify(device),
  });
}
