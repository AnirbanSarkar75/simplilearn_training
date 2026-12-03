import { useId, useState, type FormEvent } from "react";
import { DEVICE_STATUSES, DEVICE_TYPES, type DeviceCreate } from "./types";

const IPV4_PATTERN =
  /^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3}$/;

type FieldErrors = Partial<Record<keyof DeviceCreate, string>>;

export function validateDevice(values: DeviceCreate): FieldErrors {
  const errors: FieldErrors = {};
  if (!values.device_id.trim()) errors.device_id = "Device ID is required.";
  if (!values.name.trim()) errors.name = "Name is required.";
  if (!IPV4_PATTERN.test(values.ip_address.trim())) {
    errors.ip_address = "Enter a valid IPv4 address, such as 192.168.10.1.";
  }
  return errors;
}

const EMPTY_VALUES: DeviceCreate = {
  device_id: "",
  name: "",
  device_type: "router",
  ip_address: "",
  status: "online",
};

interface DeviceFormProps {
  submitting: boolean;
  onSubmit: (device: DeviceCreate) => Promise<string | null>;
  onCancel: () => void;
}

export function DeviceForm({ submitting, onSubmit, onCancel }: DeviceFormProps) {
  const [values, setValues] = useState<DeviceCreate>(EMPTY_VALUES);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const idPrefix = useId();

  function update<K extends keyof DeviceCreate>(key: K, value: DeviceCreate[K]) {
    setValues((previous) => ({ ...previous, [key]: value }));
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (submitting) return;

    const payload: DeviceCreate = {
      ...values,
      device_id: values.device_id.trim(),
      name: values.name.trim(),
      ip_address: values.ip_address.trim(),
    };
    const fieldErrors = validateDevice(payload);
    setErrors(fieldErrors);
    setServerError(null);
    if (Object.keys(fieldErrors).length > 0) return;

    const error = await onSubmit(payload);
    if (error) setServerError(error);
  }

  const fieldId = (name: string) => `${idPrefix}-${name}`;
  const errorId = (name: string) => `${idPrefix}-${name}-error`;

  return (
    <form className="device-form" onSubmit={handleSubmit} noValidate>
      {serverError && (
        <p role="alert" className="error">
          {serverError}
        </p>
      )}

      <div className="form-grid">
        <div className="field">
          <label htmlFor={fieldId("device-id")}>Device ID</label>
          <input
            id={fieldId("device-id")}
            name="device_id"
            type="text"
            autoComplete="off"
            value={values.device_id}
            disabled={submitting}
            aria-invalid={errors.device_id ? true : undefined}
            aria-describedby={errors.device_id ? errorId("device-id") : undefined}
            onChange={(event) => update("device_id", event.target.value)}
          />
          {errors.device_id && (
            <p id={errorId("device-id")} className="field-error">
              {errors.device_id}
            </p>
          )}
        </div>

        <div className="field">
          <label htmlFor={fieldId("name")}>Name</label>
          <input
            id={fieldId("name")}
            name="name"
            type="text"
            autoComplete="off"
            value={values.name}
            disabled={submitting}
            aria-invalid={errors.name ? true : undefined}
            aria-describedby={errors.name ? errorId("name") : undefined}
            onChange={(event) => update("name", event.target.value)}
          />
          {errors.name && (
            <p id={errorId("name")} className="field-error">
              {errors.name}
            </p>
          )}
        </div>

        <div className="field">
          <label htmlFor={fieldId("device-type")}>Device type</label>
          <select
            id={fieldId("device-type")}
            name="device_type"
            value={values.device_type}
            disabled={submitting}
            onChange={(event) =>
              update("device_type", event.target.value as DeviceCreate["device_type"])
            }
          >
            {DEVICE_TYPES.map((type) => (
              <option key={type} value={type}>
                {type}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor={fieldId("ip-address")}>IP address</label>
          <input
            id={fieldId("ip-address")}
            name="ip_address"
            type="text"
            inputMode="decimal"
            autoComplete="off"
            placeholder="192.168.10.1"
            value={values.ip_address}
            disabled={submitting}
            aria-invalid={errors.ip_address ? true : undefined}
            aria-describedby={errors.ip_address ? errorId("ip-address") : undefined}
            onChange={(event) => update("ip_address", event.target.value)}
          />
          {errors.ip_address && (
            <p id={errorId("ip-address")} className="field-error">
              {errors.ip_address}
            </p>
          )}
        </div>

        <div className="field">
          <label htmlFor={fieldId("status")}>Status</label>
          <select
            id={fieldId("status")}
            name="status"
            value={values.status}
            disabled={submitting}
            onChange={(event) =>
              update("status", event.target.value as DeviceCreate["status"])
            }
          >
            {DEVICE_STATUSES.map((status) => (
              <option key={status} value={status}>
                {status}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="form-actions">
        <button type="button" className="secondary" onClick={onCancel} disabled={submitting}>
          Cancel
        </button>
        <button type="submit" className="primary" disabled={submitting} aria-busy={submitting}>
          {submitting ? "Registering…" : "Register device"}
        </button>
      </div>
    </form>
  );
}
