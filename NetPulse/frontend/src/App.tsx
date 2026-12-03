import { useEffect, useState } from "react";
import { createDevice, getDeviceSummary, listDevices } from "./api";
import type { DeviceQuery } from "./api";
import { DeviceFilterBar } from "./DeviceFilterBar";
import { DeviceForm } from "./DeviceForm";
import { DeviceTable } from "./DeviceTable";
import { SummaryCards } from "./SummaryCards";
import type { Device, DeviceCreate, DeviceSummary, FilterState } from "./types";
import { Snowfall } from "falling-snow/react";
import { Santa, SantaCap } from "./Santa";

const NO_FILTERS: FilterState = { search: "", status: "", deviceType: "" };
const SEARCH_DEBOUNCE_MS = 300;

function messageFrom(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}

export default function App() {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [filters, setFilters] = useState<FilterState>(NO_FILTERS);
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [summary, setSummary] = useState<DeviceSummary | null>(null);
  const [summaryError, setSummaryError] = useState<string | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [formOpen, setFormOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const { status, deviceType } = filters;
  const hasActiveFilters = filters.search.trim() !== "" || status !== "" || deviceType !== "";

  useEffect(() => {
    const timer = window.setTimeout(
      () => setDebouncedSearch(filters.search.trim()),
      SEARCH_DEBOUNCE_MS,
    );
    return () => window.clearTimeout(timer);
  }, [filters.search]);

  useEffect(() => {
    const controller = new AbortController();
    const query: DeviceQuery = {
      search: debouncedSearch || undefined,
      status: status || undefined,
      device_type: deviceType || undefined,
    };
    setLoading(true);
    setLoadError(null);
    listDevices(query, controller.signal)
      .then((items) => {
        setDevices(items);
        setLoading(false);
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        setLoadError(messageFrom(error));
        setLoading(false);
      });
    return () => controller.abort();
  }, [debouncedSearch, status, deviceType, refreshKey]);

  useEffect(() => {
    const controller = new AbortController();
    getDeviceSummary(controller.signal)
      .then((next) => {
        setSummary(next);
        setSummaryError(null);
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setSummaryError(messageFrom(error));
      });
    return () => controller.abort();
  }, [refreshKey]);

  function updateFilters(patch: Partial<FilterState>) {
    setFilters((previous) => ({ ...previous, ...patch }));
  }

  function clearFilters() {
    setFilters(NO_FILTERS);
    setDebouncedSearch("");
  }

  async function handleRegister(device: DeviceCreate): Promise<string | null> {
    setSubmitting(true);
    try {
      const created = await createDevice(device);
      setFormOpen(false);
      setNotice(`Device ${created.device_id} registered.`);
    } catch (error) {
      return messageFrom(error);
    } finally {
      setSubmitting(false);
    }
    setRefreshKey((key) => key + 1);
    return null;
  }

  function openForm() {
    setNotice(null);
    setFormOpen(true);
  }

  return (
    <main className="app">
      <Snowfall fullScreen />
      <Santa />
      <header className="app-header">
        <h1>
          <SantaCap /> NetPulse
        </h1>
        <button
          type="button"
          className="primary"
          onClick={openForm}
          disabled={formOpen}
          aria-expanded={formOpen}
          aria-controls="add-device-panel"
        >
          Add Device
        </button>
      </header>

      {notice && (
        <p role="status" className="notice">
          {notice}
        </p>
      )}

      {summaryError && (
        <div role="alert" className="error">
          <p>{summaryError}</p>
        </div>
      )}
      {!summaryError && summary === null && <p role="status">Loading summary…</p>}
      {!summaryError && summary !== null && (
        <SummaryCards
          total={summary.total_devices}
          online={summary.online_count}
          offline={summary.offline_count}
        />
      )}

      {formOpen && (
        <section id="add-device-panel" className="panel" aria-labelledby="add-device-heading">
          <h2 id="add-device-heading">Register device</h2>
          <DeviceForm
            submitting={submitting}
            onSubmit={handleRegister}
            onCancel={() => setFormOpen(false)}
          />
        </section>
      )}

      <section className="panel" aria-labelledby="inventory-heading">
        <h2 id="inventory-heading">Device inventory</h2>
        <DeviceFilterBar
          filters={filters}
          hasActiveFilters={hasActiveFilters}
          onChange={updateFilters}
          onClear={clearFilters}
        />
        {loading && <p role="status">Loading devices…</p>}
        {!loading && loadError && (
          <div role="alert" className="error">
            <p>{loadError}</p>
            <button
              type="button"
              className="secondary"
              onClick={() => setRefreshKey((key) => key + 1)}
            >
              Retry
            </button>
          </div>
        )}
        {!loading && !loadError && devices.length === 0 && (
          <p>
            {hasActiveFilters
              ? "No devices match the current filters. Clear filters to see all devices."
              : "No devices registered yet. Use Add Device to register one."}
          </p>
        )}
        {!loading && !loadError && devices.length > 0 && <DeviceTable devices={devices} />}
      </section>
    </main>
  );
}
