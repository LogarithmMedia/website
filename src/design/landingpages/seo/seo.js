(() => {
  const scenarios = {
    local: [
      ['how to choose a home cleaning service','A guide to choosing a home cleaning service','Answer common questions and explain what customers should look for before they book.','Helpful educational page'],
      ['weekly cleaning vs one-time deep cleaning','Weekly cleaning compared with deep cleaning','Explain the differences, typical scope and which option suits different needs.','Service comparison page'],
      ['home cleaning service near me','Home cleaning services in your area','Present genuine service areas, contact details and a clear way to request an appointment.','Local service page']
    ],
    commerce: [
      ['how to choose a desk lamp','How to choose a desk lamp','Explain lighting, size and useful features with practical examples.','Buying guide'],
      ['LED desk lamp vs traditional desk lamp','LED and traditional desk lamps compared','Help shoppers compare features and link to relevant product categories.','Comparison guide'],
      ['buy adjustable desk lamp online','Adjustable desk lamps','Show relevant products, clear specifications and straightforward purchase information.','Product category page']
    ],
    b2b: [
      ['how does inventory management work','A practical guide to inventory management','Explain workflows, common problems and useful evaluation criteria.','Educational resource'],
      ['inventory management software comparison','Compare inventory management approaches','Describe relevant features, integration needs and evaluation criteria.','Solution comparison page'],
      ['inventory management software consultation','Inventory management solutions for businesses','Clarify the service scope, audience and how to arrange a consultation.','Commercial service page']
    ]
  };
  const scenario = document.querySelector('#seo-scenario');
  const intent = document.querySelector('#seo-intent');
  const updateSearch = () => {
    const [query,title,copy,priority] = scenarios[scenario.value][intent.selectedIndex];
    document.querySelector('#seo-query').textContent = query;
    document.querySelector('#seo-result-title').textContent = title;
    document.querySelector('#seo-result-copy').textContent = copy;
    document.querySelector('#seo-result-priority').textContent = 'Priority: ' + priority;
    document.querySelector('#seo-live').textContent = 'Example updated: ' + title;
  };
  scenario.addEventListener('change',updateSearch);
  intent.addEventListener('change',updateSearch);
  const metrics = {
    clicks: {label:'Organic clicks', values:[420,510,470,680,740,920], note:'Understand visits earned from search results.'},
    impressions: {label:'Search impressions', values:[8400,9900,11600,10500,13200,15800], note:'Understand how often pages appeared in search results.'},
    enquiries: {label:'Organic enquiries', values:[8,11,10,14,13,18], note:'Connect search discovery with relevant business actions where tracking is available.'}
  };
  const metric = document.querySelector('#seo-metric');
  metric.addEventListener('change', () => {
    const {label,values,note} = metrics[metric.value];
    const chart = document.querySelector('#seo-chart');
    const max = Math.max(...values);
    Array.from(chart.children).forEach((bar,index) => bar.style.setProperty('--bar', (values[index]/max*100)+'%'));
    chart.setAttribute('aria-label','Illustrative '+label.toLowerCase()+' in periods one to six: '+values.join(', '));
    document.querySelector('#seo-total').textContent = values.at(-1).toLocaleString('en-IN');
    document.querySelector('#seo-metric-name').textContent = label + ' in period 6';
    document.querySelector('#seo-metric-note').textContent = note;
  });
})();
