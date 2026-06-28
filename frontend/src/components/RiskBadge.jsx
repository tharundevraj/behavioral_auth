export default function RiskBadge({ level }) {
  const cls = level === "Low" ? "badge-low" : level === "Medium" ? "badge-medium" : "badge-high";
  return <span className={cls}>{level} Risk</span>;
}