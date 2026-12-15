import React, { useCallback, useEffect, useRef } from "react";
import ReactECharts from "echarts-for-react";
import type { EChartsInstance } from "echarts-for-react";

export default function ResponsiveChart(props: React.ComponentProps<typeof ReactECharts>) {
  const chartRef = useRef<ReactECharts>(null);
  const roRef = useRef<ResizeObserver | null>(null);
  const domRef = useRef<HTMLElement | null>(null);
  const disposedRef = useRef(false);

  const cleanup = useCallback(() => {
    disposedRef.current = true;
    if (roRef.current) {
      roRef.current.disconnect();
      roRef.current = null;
    }
    domRef.current = null;
  }, []);

  useEffect(() => cleanup, [cleanup]);

  const handleReady = useCallback((instance: EChartsInstance) => {
    const dom = instance.getDom();
    domRef.current = dom;
    disposedRef.current = false;
    if (roRef.current) roRef.current.disconnect();
    let pending = false;
    const schedule = () => {
      if (pending || disposedRef.current) return;
      pending = true;
      requestAnimationFrame(() => {
        pending = false;
        if (disposedRef.current) return;
        const inst = chartRef.current?.getEchartsInstance();
        if (!inst || inst.isDisposed()) return;
        const el = domRef.current;
        if (!el) return;
        const w = el.clientWidth;
        const h = el.clientHeight;
        if (w <= 0 || h <= 0) return;
        const cw = inst.getWidth();
        const ch = inst.getHeight();
        if (cw !== w || ch !== h) {
          inst.resize({ width: w, height: h });
        }
      });
    };
    const ro = new ResizeObserver(() => schedule());
    ro.observe(dom);
    roRef.current = ro;
    schedule();
    if (typeof props.onChartReady === "function") props.onChartReady(instance);
  }, [props.onChartReady]);

  return (
    <ReactECharts
      {...props}
      ref={chartRef}
      autoResize={false}
      onChartReady={handleReady}
    />
  );
}
