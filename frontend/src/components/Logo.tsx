import icon from "../assets/brand/stocknova-icon.svg";

/** StockNova logo: mark + wordmark. Text follows the theme colours (light and dark). */
export function Logo({ size = 40, tagline = true }: { size?: number; tagline?: boolean }) {
  return (
    <div className="logo" aria-label="StockNova, AI-Powered PSX Assistant">
      <img src={icon} alt="" width={size * 1.25} height={size} />
      <div>
        <div className="logo__name" style={{ fontSize: size * 0.56 }}>
          Stock<b>Nova</b>
        </div>
        {tagline && <div className="logo__tagline" style={{ fontSize: size * 0.27 }}>AI-Powered PSX Assistant</div>}
      </div>
    </div>
  );
}
