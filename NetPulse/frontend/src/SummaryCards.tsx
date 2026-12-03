interface SummaryCardsProps {
  total: number;
  online: number;
  offline: number;
}

export function SummaryCards({ total, online, offline }: SummaryCardsProps) {
  return (
    <section className="cards" aria-label="Device summary">
      <article className="card">
        <h2>Total Devices</h2>
        <p className="card-value">{total}</p>
      </article>
      <article className="card card-online">
        <h2>Online Devices</h2>
        <p className="card-value">{online}</p>
      </article>
      <article className="card card-offline">
        <h2>Offline Devices</h2>
        <p className="card-value">{offline}</p>
      </article>
    </section>
  );
}
