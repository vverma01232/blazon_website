// Product helpers shared by the home page, the product list and the product page.
window.Blazon = {
  price: function (mrp) { return '\u20b9' + Number(mrp).toFixed(2); },

  // Products matching a search text and a form group ('all' for every form)
  filter: function (products, query, group) {
    var words = query.toLowerCase().split(/\s+/).filter(Boolean);
    return products.filter(function (p) {
      if (group !== 'all' && p.group !== group) return false;
      var text = [p.name, p.pack, p.form, p.tag, p.area, p.desc].join(' ').toLowerCase();
      return words.every(function (w) { return text.indexOf(w) !== -1; });
    });
  },

  // The product photo, or the drawn carton for products that have no photo yet
  picture: function (p, large) {
    if (p.image) {
      var img = document.createElement('img');
      img.src = p.image;
      img.alt = p.name + ' ' + p.pack;
      if (!large) img.loading = 'lazy';
      else img.addEventListener('load', function () { img.classList.toggle('fit', img.naturalWidth >= img.naturalHeight); });
      return img;
    }
    var pack = document.createElement('div');
    pack.className = large ? 'pack pack-lg' : 'pack';
    pack.appendChild(document.createElement('span')).textContent = p.name;
    return pack;
  },

  // One product card (same markup as the static cards in index.html)
  card: function (p) {
    var card = document.createElement('article');
    card.className = 'product-card';
    card.style.setProperty('--c', p.color);
    card.innerHTML = '<div class="product-img"></div>' +
      '<h3><a></a></h3><span class="tag"></span><p class="product-desc"></p>' +
      '<p class="product-pack"></p><p class="product-price"><small>MRP</small> <span></span></p>';
    card.querySelector('.product-img').appendChild(this.picture(p));
    var link = card.querySelector('a');
    link.textContent = p.name;
    link.href = 'product.html?p=' + encodeURIComponent(p.slug);
    card.querySelector('.tag').textContent = p.tag || p.form;
    var desc = card.querySelector('.product-desc');
    if (p.desc) desc.textContent = p.desc; else desc.remove();
    card.querySelector('.product-pack').textContent = p.pack;
    card.querySelector('.product-price span').textContent = this.price(p.mrp);
    return card;
  }
};

// Shared behaviour for every page: header shadow, scroll reveal, active nav link,
// back-to-top button and the enquiry form.
(function () {
  var header = document.querySelector('.site-header');

  // Back-to-top button
  var toTop = document.createElement('button');
  toTop.type = 'button';
  toTop.className = 'to-top';
  toTop.setAttribute('aria-label', 'Back to top');
  toTop.innerHTML = '<svg class="icon"><use href="#i-arrow"/></svg>';
  toTop.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: 'smooth' }); });
  document.body.appendChild(toTop);

  function onScroll() {
    header.classList.toggle('scrolled', window.scrollY > 10);
    toTop.classList.toggle('show', window.scrollY > 600);
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  if (!('IntersectionObserver' in window)) return;

  // Fade sections and cards in as they scroll into view
  var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduceMotion) {
    var targets = document.querySelectorAll(
      '.hero-copy, .hero-features li, .about-media, .about-copy, .focus-card, .area-card, ' +
      '.products-head, .product-card, .quality-intro, .quality-list li, .why-list li, ' +
      '.mission-inner, .cta-inner, .contact-info, .contact-form, ' +
      '.pd-gallery, .pd-info, .pd-cards article, .pd-note, ' +
      '.therapeutic .container > h2, .why h2, .pd-details h2, .pd-related h2'
    );
    var revealer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var el = entry.target;
        revealer.unobserve(el);
        el.classList.add('is-visible');
        // Drop the helper classes afterwards so each element's own hover transition takes over again
        setTimeout(function () {
          el.classList.remove('reveal', 'is-visible');
          el.style.transitionDelay = '';
        }, 1100);
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });

    targets.forEach(function (el) {
      // Stagger siblings (cards in a grid) slightly
      var index = Array.prototype.indexOf.call(el.parentNode.children, el);
      el.style.transitionDelay = Math.min(index, 5) * 70 + 'ms';
      el.classList.add('reveal');
      revealer.observe(el);
    });
  }

  // Highlight the nav link of the section currently in view (pages with in-page #links only)
  var links = {};
  document.querySelectorAll('.main-nav a[href^="#"]').forEach(function (a) { links[a.getAttribute('href').slice(1)] = a; });
  var ids = Object.keys(links);
  if (ids.length) {
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        ids.forEach(function (id) { links[id].classList.toggle('active', id === entry.target.id); });
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    ids.forEach(function (id) {
      var section = document.getElementById(id);
      if (section) spy.observe(section);
    });
  }
})();

// Enquiry form: there is no server behind this site yet, so the form opens the visitor's
// email app with the enquiry filled in. Replace this with a real form endpoint when one exists.
(function () {
  var form = document.querySelector('.contact-form');
  if (!form) return;
  form.addEventListener('submit', function (event) {
    event.preventDefault();
    var f = form.elements;
    var body = [
      'Name: ' + f.name.value,
      'Phone: ' + f.phone.value,
      'Email: ' + f.email.value,
      'Company / Organization: ' + f.company.value,
      'Enquiry type: ' + f.type.value,
      '',
      f.message.value
    ].join('\n');
    window.location.href = 'mailto:blazonbiotek@gmail.com?subject=' +
      encodeURIComponent(f.type.value + ' from ' + f.name.value) + '&body=' + encodeURIComponent(body);

    var status = form.querySelector('.form-status');
    if (!status) {
      status = document.createElement('p');
      status.className = 'form-status';
      status.setAttribute('role', 'status');
      form.querySelector('.form-side').appendChild(status);
    }
    status.textContent = 'Your email app should now open with the enquiry ready to send.';
  });
})();
