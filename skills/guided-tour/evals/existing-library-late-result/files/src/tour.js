import { driver } from 'driver.js';
import 'driver.js/dist/driver.css';
import { t } from './i18n.js';

export const tour = driver({
  popoverClass: 'app-popover',
  overlayClickBehavior: 'none',
  steps: [
    { element: '[data-tour="map"]', popover: { title: t('tour.map.title'), description: t('tour.map.body') } },
    { element: '[data-tour="publish"]', advanceOn: 'click', popover: { title: t('tour.publish.title'), instruction: t('tour.publish.body') } },
    { element: '[data-tour="receipt"]', popover: { title: t('tour.receipt.title'), description: t('tour.receipt.body') } },
  ],
});
