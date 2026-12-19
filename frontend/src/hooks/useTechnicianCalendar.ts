import { useCallback, useEffect, useRef, useState } from 'react';
import { canReserve, jobLabel, sortJobsByStart } from '../lib/jobs';
import { getParts, reserveParts } from '../services/partsService';
import { errorMessageOf } from '../services/http';
import { bookJob as postJob, getJobsForTechnician, getTechnicians } from '../services/technicianService';
import type { Job, Part, Priority, ReservationFormLine, Technician } from '../types';

const EMPTY_LINE: ReservationFormLine = { partId: null, quantity: null };

/** State and actions of the technician calendar. Behaviour mirrors the Angular TechnicianCalendarComponent. */
export function useTechnicianCalendar(onReserved: () => void) {
  const [technicians, setTechnicians] = useState<Technician[]>([]);
  const [selectedTechnicianId, setSelectedTechnicianId] = useState<number | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [newCustomerName, setNewCustomerName] = useState('');
  const [newStartTime, setNewStartTime] = useState('');
  const [newEndTime, setNewEndTime] = useState('');
  const [newPriority, setNewPriority] = useState<Priority>('P3');
  const [errorMessage, setErrorMessage] = useState('');
  const [parts, setParts] = useState<Part[]>([]);
  const [reservingJob, setReservingJob] = useState<Job | null>(null);
  const [reserveLines, setReserveLines] = useState<ReservationFormLine[]>([]);
  const [confirming, setConfirming] = useState(false);
  const [reserveErrorMessage, setReserveErrorMessage] = useState('');
  const [reserveSuccessMessage, setReserveSuccessMessage] = useState('');

  // Ignore a jobs answer that arrives after another technician was selected.
  const latestTechnician = useRef<number | null>(null);

  const loadJobs = useCallback((technicianId: number) => {
    // Like the Angular code, a failed jobs load shows nothing.
    getJobsForTechnician(technicianId)
      .then(list => {
        if (latestTechnician.current === technicianId) {
          setJobs(sortJobsByStart(list));
        }
      })
      .catch(() => undefined);
  }, []);

  const cancelReserve = useCallback(() => {
    setReservingJob(null);
    setReserveLines([]);
    setConfirming(false);
    setReserveErrorMessage('');
  }, []);

  const selectTechnician = useCallback((technicianId: number) => {
    latestTechnician.current = technicianId;
    setSelectedTechnicianId(technicianId);
    setErrorMessage('');
    cancelReserve();
    setReserveSuccessMessage('');
    loadJobs(technicianId);
  }, [cancelReserve, loadJobs]);

  useEffect(() => {
    let active = true;
    // Like the Angular code, a failed technician load shows nothing.
    getTechnicians()
      .then(list => {
        if (!active) return;
        setTechnicians(list);
        if (list.length > 0) {
          selectTechnician(list[0].id);
        }
      })
      .catch(() => undefined);
    return () => { active = false; };
  }, [selectTechnician]);

  const bookJob = useCallback(() => {
    if (selectedTechnicianId === null || !newCustomerName || !newStartTime || !newEndTime) {
      setErrorMessage('Fill in customer name, start time, and end time.');
      return;
    }
    setErrorMessage('');
    postJob({
      technicianId: selectedTechnicianId,
      customerName: newCustomerName,
      startTime: newStartTime,
      endTime: newEndTime,
      priority: newPriority,
    })
      .then(() => {
        setNewCustomerName('');
        setNewStartTime('');
        setNewEndTime('');
        loadJobs(selectedTechnicianId);
      })
      .catch(err => setErrorMessage(errorMessageOf(err, 'Could not book this job.')));
  }, [selectedTechnicianId, newCustomerName, newStartTime, newEndTime, newPriority, loadJobs]);

  const startReserve = useCallback((job: Job) => {
    if (!canReserve(job)) return;
    setReservingJob(job);
    setReserveLines([{ ...EMPTY_LINE }]);
    setConfirming(false);
    setReserveErrorMessage('');
    setReserveSuccessMessage('');
    getParts()
      .then(setParts)
      .catch(err => setReserveErrorMessage(errorMessageOf(err, 'Could not load the parts list.')));
  }, []);

  const addLine = useCallback(() => {
    setReserveLines(lines => [...lines, { ...EMPTY_LINE }]);
  }, []);

  const removeLine = useCallback((index: number) => {
    setReserveLines(lines => (lines.length > 1 ? lines.filter((_, i) => i !== index) : lines));
  }, []);

  const updateLine = useCallback((index: number, change: Partial<ReservationFormLine>) => {
    setReserveLines(lines => lines.map((l, i) => (i === index ? { ...l, ...change } : l)));
  }, []);

  const reviewReservation = useCallback(() => {
    setReserveErrorMessage('');
    if (reserveLines.some(l => l.partId === null || l.quantity === null)) {
      setReserveErrorMessage('Choose a part and enter a quantity on every line.');
      return;
    }
    setConfirming(true);
  }, [reserveLines]);

  const backToEdit = useCallback(() => setConfirming(false), []);

  const partName = useCallback((partId: number | null): string => {
    const part = parts.find(p => p.id === Number(partId));
    return part ? part.name : 'part ' + partId;
  }, [parts]);

  const confirmReservation = useCallback(() => {
    if (reservingJob === null) return;
    const job = reservingJob;
    const lines = reserveLines.map(l => ({ partId: Number(l.partId), quantity: Number(l.quantity) }));
    setReserveErrorMessage('');
    reserveParts(job.id, { lines })
      .then(result => {
        setReserveSuccessMessage(
          'Reserved for job ' + jobLabel(job) + ': '
          + result.reserved.map(r => r.quantity + ' x ' + partName(r.partId)).join(', ') + '.');
        cancelReserve();
        onReserved();
      })
      .catch(err => {
        setConfirming(false);
        setReserveErrorMessage(errorMessageOf(err, 'Could not reserve these parts.'));
      });
  }, [reservingJob, reserveLines, partName, cancelReserve, onReserved]);

  const submitReserve = useCallback(() => {
    if (confirming) confirmReservation(); else reviewReservation();
  }, [confirming, confirmReservation, reviewReservation]);

  return {
    technicians, selectedTechnicianId, jobs, parts,
    newCustomerName, newStartTime, newEndTime, newPriority, errorMessage,
    setNewCustomerName, setNewStartTime, setNewEndTime, setNewPriority,
    reservingJob, reserveLines, confirming, reserveErrorMessage, reserveSuccessMessage,
    selectTechnician, bookJob, startReserve, addLine, removeLine, updateLine,
    cancelReserve, backToEdit, submitReserve, partName,
  };
}