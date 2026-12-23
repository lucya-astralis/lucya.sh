// Where I have been. The globe (concept/travel/) holds every country, every Land
// and every prefecture; what is listed here stands up from it. A new place is a
// line here and its flag as images/flags/<id>.svg. Ids are ISO 3166.

/** the countries; `of` counts the parts of the ones the map cuts up, `at` is where the name goes */
export const countries = [
  { id: 'DE', name: 'Germany', of: 16, part: 'Bundesland', at: [10.2, 51] },
  { id: 'AT', name: 'Austria' },
  { id: 'CZ', name: 'Czechia' },
  { id: 'HR', name: 'Croatia' },
  { id: 'FR', name: 'France' },
  { id: 'ES', name: 'Spain' },
  { id: 'JP', name: 'Japan', of: 47, part: 'Prefecture', at: [138, 36.4], ja: '日本' },
];

export const regions = [
  { id: 'DE-BW', name: 'Baden-Württemberg' },
  { id: 'DE-BY', name: 'Bavaria' },
  { id: 'DE-BE', name: 'Berlin' },
  { id: 'DE-BB', name: 'Brandenburg' },
  { id: 'DE-HH', name: 'Hamburg' },
  { id: 'DE-HE', name: 'Hesse' },
  { id: 'DE-NI', name: 'Lower Saxony' },
  { id: 'DE-SN', name: 'Saxony' },
  { id: 'DE-TH', name: 'Thuringia' },
  // north to south
  { id: 'JP-01', name: 'Hokkaidō', ja: '北海道' },
  { id: 'JP-04', name: 'Miyagi', ja: '宮城県' },
  { id: 'JP-07', name: 'Fukushima', ja: '福島県' },
  { id: 'JP-08', name: 'Ibaraki', ja: '茨城県' },
  { id: 'JP-09', name: 'Tochigi', ja: '栃木県' },
  { id: 'JP-10', name: 'Gunma', ja: '群馬県' },
  { id: 'JP-11', name: 'Saitama', ja: '埼玉県' },
  { id: 'JP-12', name: 'Chiba', ja: '千葉県' },
  { id: 'JP-13', name: 'Tokyo', ja: '東京都' },
  { id: 'JP-14', name: 'Kanagawa', ja: '神奈川県' },
  { id: 'JP-26', name: 'Kyoto', ja: '京都府' },
  { id: 'JP-27', name: 'Osaka', ja: '大阪府' },
  { id: 'JP-28', name: 'Hyōgo', ja: '兵庫県' },
  { id: 'JP-29', name: 'Nara', ja: '奈良県' },
  { id: 'JP-47', name: 'Okinawa', ja: '沖縄県' },
];

/** `in` is the region or country it stands in, `at` its longitude and latitude, `side` where
 *  its code goes on the map, so that neighbours keep clear of each other */
export const airports = [
  { id: 'MUC', name: 'Munich', in: 'DE-BY', at: [11.7861, 48.3538], side: 'r' },
  { id: 'FRA', name: 'Frankfurt', in: 'DE-HE', at: [8.5584, 50.0267], side: 'l' },
  { id: 'CDG', name: 'Paris Charles de Gaulle', in: 'FR', at: [2.5541, 49.009], side: 'l' },
  { id: 'BWK', name: 'Brač', in: 'HR', at: [16.6784, 43.2845], side: 'r' },
  { id: 'ACE', name: 'Lanzarote', in: 'ES', at: [-13.6052, 28.9455], side: 'r' },
  { id: 'CTS', name: 'Sapporo New Chitose', in: 'JP-01', at: [141.6904, 42.7748], side: 'r' },
  { id: 'NRT', name: 'Tokyo Narita', in: 'JP-12', at: [140.3887, 35.7686], side: 'r' },
  { id: 'HND', name: 'Tokyo Haneda', in: 'JP-13', at: [139.787, 35.5497], side: 'l' },
  { id: 'ITM', name: 'Osaka Itami', in: 'JP-27', at: [135.4408, 34.7809], side: 'r' },
  { id: 'KIX', name: 'Kansai', in: 'JP-27', at: [135.244, 34.4273], side: 'l' },
];
