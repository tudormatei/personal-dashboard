import { useEffect, useState } from "react";

import { requestBank } from "./Categories/api";

type Loaded<T> = {
  key: string;
  data: T | null;
  error: string | null;
};

export const useBankData = <T>(path: string, failure: string, version = 0) => {
  const key = `${version} ${path}`;
  const [{ key: loadedKey, data, error }, setLoaded] = useState<Loaded<T>>({
    key: "",
    data: null,
    error: null,
  });

  useEffect(() => {
    let active = true;

    void requestBank<T>(path, failure).then((result) => {
      if (active) setLoaded({ key, ...result });
    });

    return () => {
      active = false;
    };
  }, [key, path, failure]);

  return { data, error, loading: loadedKey !== key };
};
