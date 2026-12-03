export type DeviceType = "router" | "switch" | "server";
export type DeviceStatus = "online" | "offline";

export interface Device {
  device_id: string;
  name: string;
  device_type: DeviceType;
  ip_address: string;
  status: DeviceStatus;
}

export type DeviceCreate = Device;

export const DEVICE_TYPES: readonly DeviceType[] = ["router", "switch", "server"];
export const DEVICE_STATUSES: readonly DeviceStatus[] = ["online", "offline"];

export interface DeviceSummary {
  total_devices: number;
  online_count: number;
  offline_count: number;
  device_types: string[];
}

export interface FilterState {
  search: string;
  status: DeviceStatus | "";
  deviceType: DeviceType | "";
}
