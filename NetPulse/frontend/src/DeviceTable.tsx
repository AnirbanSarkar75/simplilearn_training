import type { Device } from "./types";

interface DeviceTableProps {
  devices: Device[];
}

export function DeviceTable({ devices }: DeviceTableProps) {
  return (
    <div className="table-wrap">
      <table>
        <caption className="visually-hidden">Registered network devices</caption>
        <thead>
          <tr>
            <th scope="col">ID</th>
            <th scope="col">Name</th>
            <th scope="col">Type</th>
            <th scope="col">IP address</th>
            <th scope="col">Status</th>
          </tr>
        </thead>
        <tbody>
          {devices.map((device) => (
            <tr key={device.device_id}>
              <td>{device.device_id}</td>
              <td>{device.name}</td>
              <td>{device.device_type}</td>
              <td>{device.ip_address}</td>
              <td>
                <span className={`status status-${device.status}`}>{device.status}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
