import { useEffect, useState } from "react";
import { loadTrace } from "./api";
import type { Trace } from "./contracts";
export function useTrace(id?: string) {
  const [state, setState] = useState<{
    data?: Trace;
    error?: string;
    loading: boolean;
  }>({ loading: false });
  useEffect(() => {
    let active = true;
    setState({ loading: !!id });
    if (id)
      void loadTrace(id)
        .then((data) => {
          if (active) setState({ data, loading: false });
        })
        .catch(() => {
          if (active)
            setState({
              error: "Trace unavailable, expired, or service unreachable.",
              loading: false,
            });
        });
    return () => {
      active = false;
    };
  }, [id]);
  return state;
}
