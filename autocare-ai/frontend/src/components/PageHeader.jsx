export default function PageHeader({ icon: Icon, title, description, actions }) {
  return (
    <div className="page-head">
      <div>
        {Icon && (
          <div className="ph-icon">
            <Icon aria-hidden="true" />
          </div>
        )}
        <h1>{title}</h1>
        {description && <p className="subtitle">{description}</p>}
      </div>
      {actions && <div className="row">{actions}</div>}
    </div>
  );
}
