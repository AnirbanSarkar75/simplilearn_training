export function SantaCap() {
  return <img className="santa-cap" src="/logo.png" alt="" aria-hidden="true" />;
}

export function Santa() {
  return (
    <div className="santa-track" aria-hidden="true">
      <div className="santa-sleigh">
        <img className="santa-image" src="/santa-pick.png" alt="" />
        <span className="santa-gift santa-gift-1" />
        <span className="santa-gift santa-gift-2" />
        <span className="santa-gift santa-gift-3" />
      </div>
    </div>
  );
}
