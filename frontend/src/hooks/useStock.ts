import { useCallback, useEffect, useState } from 'react';
import { errorMessageOf } from '../services/http';
import { getParts } from '../services/partsService';
import type { Part } from '../types';

/** Loads the parts stock on mount, again when `reloadSignal` changes, and on demand. */
export function useStock(reloadSignal: number) {
  const [parts, setParts] = useState<Part[]>([]);
  const [errorMessage, setErrorMessage] = useState('');

  const loadParts = useCallback(() => {
    setErrorMessage('');
    getParts()
      .then(setParts)
      .catch(err => setErrorMessage(errorMessageOf(err, 'Could not load the stock.')));
  }, []);

  useEffect(() => {
    loadParts();
  }, [loadParts, reloadSignal]);

  return { parts, errorMessage, loadParts };
}