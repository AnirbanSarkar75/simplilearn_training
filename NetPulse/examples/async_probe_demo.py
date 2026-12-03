import asyncio
import time

from app.services.probe import simulate_device_probe


async def probe_sequentially(
    device_ids: list[str],
) -> list[dict[str, str | bool]]:
    results = []
    for device_id in device_ids:
        results.append(await simulate_device_probe(device_id))
    return results


async def probe_concurrently(
    device_ids: list[str],
) -> list[dict[str, str | bool]]:
    return await asyncio.gather(
        *(simulate_device_probe(device_id) for device_id in device_ids)
    )


def main() -> None:
    device_ids = ["RTR-101", "SW-102", "SRV-103"]

    started_at = time.perf_counter()
    sequential_results = asyncio.run(probe_sequentially(device_ids))
    sequential_elapsed = time.perf_counter() - started_at

    started_at = time.perf_counter()
    concurrent_results = asyncio.run(probe_concurrently(device_ids))
    concurrent_elapsed = time.perf_counter() - started_at

    print(f"Sequential results: {sequential_results}")
    print(f"Sequential elapsed: {sequential_elapsed:.3f} seconds")
    print(f"Concurrent results: {concurrent_results}")
    print(f"Concurrent elapsed: {concurrent_elapsed:.3f} seconds")


if __name__ == "__main__":
    main()