import type { FilterState } from "./types";

interface DeviceFilterBarProps {
  filters: FilterState;
  hasActiveFilters: boolean;
  onChange: (patch: Partial<FilterState>) => void;
  onClear: () => void;
}

export function DeviceFilterBar({ filters, hasActiveFilters, onChange, onClear }: DeviceFilterBarProps) {
  return (
    <div className="filter-bar" role="search">
      <div className="field">
        <label htmlFor="device-search">Search</label>
        <input
          id="device-search"
          type="search"
          placeholder="Name, ID or IP address"
          value={filters.search}
          onChange={(event) => onChange({ search: event.target.value })}
        />
      </div>
      <div className="field">
        <label htmlFor="device-status-filter">Status</label>
        <select
          id="device-status-filter"
          value={filters.status}
          onChange={(event) => onChange({ status: event.target.value as FilterState["status"] })}
        >
          <option value="">All</option>
          <option value="online">Online</option>
          <option value="offline">Offline</option>
        </select>
      </div>
      <div className="field">
        <label htmlFor="device-type-filter">Device type</label>
        <select
          id="device-type-filter"
          value={filters.deviceType}
          onChange={(event) => onChange({ deviceType: event.target.value as FilterState["deviceType"] })}
        >
          <option value="">All</option>
          <option value="router">Router</option>
          <option value="switch">Switch</option>
          <option value="server">Server</option>
        </select>
      </div>
      <div className="filter-actions">
        <button type="button" className="secondary" onClick={onClear} disabled={!hasActiveFilters}>
          Clear Filters
        </button>
      </div>
    </div>
  );
}
