import React from "react";

export function SafeTable({children}:{children:React.ReactElement<any>}) {
  const table = React.Children.toArray(children.props?.children) as React.ReactElement<any>[];
  const thead = table.find((el:any)=>el?.type==="thead") as React.ReactElement<any>|undefined;
  const tbody = table.find((el:any)=>el?.type==="tbody") as React.ReactElement<any>|undefined;
  const trs = tbody ? (React.Children.toArray(tbody.props.children) as React.ReactElement<any>[]) : [];
  const headerRow = thead ? (React.Children.toArray(thead.props.children) as React.ReactElement<any>[])[0] : undefined;
  const ths = headerRow ? (React.Children.toArray(headerRow.props.children) as React.ReactElement<any>[]) : [];

  const buttons = ths
    .map((th, i) => th?.props?.onClick ? (
      <button key={i} type="button" onClick={th.props.onClick}>{th.props.children}</button>
    ) : null)
    .filter(Boolean);

  return (
    <div className="ga-table-wrap">
      <div className="ga-table-wide">{children}</div>
      <div className="ga-table-narrow">
        {buttons.length > 0 && <div className="ga-table-toolbar">Sort by {buttons}</div>}
        {trs.map((tr, ri) => {
          const tds = React.Children.toArray(tr.props.children) as React.ReactElement<any>[];
          return (
            <dl className="ga-table-row" key={ri}>
              {tds.map((td, ci) => (
                <React.Fragment key={ci}>
                  <dt>{ths[ci]?.props?.children}</dt>
                  <dd className={td?.props?.className}>{td?.props?.children}</dd>
                </React.Fragment>
              ))}
            </dl>
          );
        })}
      </div>
    </div>
  );
}
