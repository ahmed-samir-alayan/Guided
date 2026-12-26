import { createTour, watchOperation } from '../../../skills/guided-tour/assets/guided-tour.js';

/** Steps live beside the feature. Words come from the app's own strings, read at render time. */
export function createTours({ bus, words, launcher, openForm, isFormOpen, onEvent, isCalm, haptics }) {
  const text = (key) => () => words().tour[key];
  const shared = { launcher, onEvent, haptics, motion: isCalm ? false : undefined, labels: () => words().labels };

  return {
    look: createTour({
      ...shared,
      id: 'look',
      steps: [
        { id: 'stations', target: '[data-tour="stations"]', title: text('stationsTitle'), body: text('stationsBody') },
        { id: 'readings', target: '[data-tour="readings"]', title: text('sheetTitle'), body: text('sheetBody'), placement: 'top' },
        { id: 'export', target: '[data-tour="export"]', title: text('exportTitle'), body: text('exportBody') },
      ],
    }),
    record: createTour({
      ...shared,
      id: 'record',
      steps: [
        {
          id: 'open',
          target: '[data-tour="new-sample"]',
          title: text('openTitle'),
          body: text('openBody'),
          doneWhen: isFormOpen,
        },
        {
          id: 'save',
          target: '[data-tour="form"]',
          title: text('saveTitle'),
          body: text('saveBody'),
          gap: 6,
          submit: '#save',
          fields: [ // one step: the ring goes to the box in use, then to the button
            { target: '[name="station"]', body: text('stationBody'), optional: true }, // it already has a value
            { target: '[name="ph"]', body: text('phBody') },
          ],
          prepare: openForm, // the step also works after Skip practice or Back
          watch: watchOperation(bus, {
            start: 'save-start', success: 'save-done', failure: 'save-failed', busyText: text('saveBusy'), failText: text('saveFail'),
          }),
        },
        {
          id: 'row', target: '[data-tour="new-row"]', title: text('rowTitle'), body: text('rowBody'), gap: -3,
          after: 'save', // "it is on the sheet" only when it is
          otherwise: { target: '[data-tour="readings"]', title: text('rowElseTitle'), body: text('rowElseBody'), placement: 'top' },
        },
      ],
    }),
  };
}
