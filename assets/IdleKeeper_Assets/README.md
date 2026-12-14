# IdleKeeper – Cozy Night Theme Assets

This pack contains extracted/generated artwork and simple, recolorable vector icons for the cozy room + sleeping cat concept.

## Files

- `backgrounds/hero_room_cat.png` – the main decorative hero artwork (room, circular window, cat and bed). Use it as the background of the upper hero panel. Keep the countdown text out of the image and draw it dynamically in the app.
- `app-icon/idlekeeper_app_icon.png` – 512×512 app-icon concept.
- `icons/timer_ring.svg` – separate transparent timer/progress ring; place it over the circular window area if you want an additional progress indicator.
- `icons/power.svg`, `restart.svg`, `sleep.svg`, `hibernate.svg`, `gear.svg`, `paw.svg`, `moon.svg`, `sparkles.svg` – separate vector symbols. They use `currentColor` so their color can be controlled by the app/theme.
- `source/` – the generated concept sheets kept for reference/cropping.

## Integration notes

The hero art is intentionally a single background illustration. The countdown digits, `ready` state, progress animation, action buttons, sliders, checkboxes, and text should be native UI elements, not baked into a bitmap. This keeps the timer accurate, accessible, localizable, and scalable.

The illustration's circular window is the intended countdown focal point. Position the live timer over that window and use `timer_ring.svg` only for the animated progress arc (for SVG animation, update the circle's `stroke-dashoffset`). Keep the image clipped to rounded corners in the UI.

Suggested colors: background `#100D20`, panel `#1B1630`, accent purple `#A855F7`, pink `#EC70C9`, primary text `#F5EEFF`, muted text `#B9A9D2`.
