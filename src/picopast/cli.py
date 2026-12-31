"""Command line for the pipeline: ``picopast <command>``. Run ``picopast --help``."""

from __future__ import annotations

import argparse
import json
from datetime import date

from picopast.config import load_config


def _login(args):
    from picopast.ingest import earthdata

    earthdata.login(interactive=True)
    print("Earthdata login works. Credentials are stored in ~/.netrc.")


def _check_access(args):
    """What exists for one sample month, per product, and whether we can download it."""
    from picopast.ingest import cmr, earthdata

    cfg = load_config(args.config)
    start, end = f"{args.month}-01", f"{args.month}-28"
    lines = [
        "# Data access check",
        "",
        f"Generated {date.today().isoformat()} by `picopast check-access`. Sample window: "
        f"{start} to {end}. Counts come from NASA CMR (no login needed to search).",
        "",
        "| product | collection | version | daily files | 8-day files | example | MB each |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for key, spec in cfg["products"].items():
        info = cmr.collections(short_name=spec["short_name"])
        version = info[0].get("version_id", "?") if info else "NOT FOUND"
        if spec.get("name_pattern", "*") == "*":
            daily, eight = earthdata.find(cfg, key, start, end), []
        else:
            daily = earthdata.find(cfg, key, start, end, "DAY")
            eight = earthdata.find(cfg, key, start, end, "8D")
        example = daily[0] if daily else None
        lines.append(
            f"| {key} | {spec['short_name']} | {version} | {len(daily)} | {len(eight)} | "
            f"{example.name if example else '-'} | {example.size_mb:.0f} |"
            if example
            else f"| {key} | {spec['short_name']} | {version} | 0 | {len(eight)} | - | - |"
        )
    logged_in = earthdata.is_logged_in()
    lines += ["", f"Earthdata login available: **{'yes' if logged_in else 'no'}**"
              + ("" if logged_in else " (run `picopast login`; downloads are blocked until then)"), ""]
    out = cfg.path("reports") / "data_access.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines))
    print("\n".join(lines))


def _inventory(args):
    from picopast.insitu import inventory

    print("wrote", inventory.run(load_config(args.config), skip_seabass=args.skip_seabass))


def _fetch_open(args):
    from picopast.ingest import open_data

    cfg = load_config(args.config)
    print("indices:", {k: str(v) for k, v in open_data.fetch_indices(cfg).items()})
    for year in range(args.start_year, args.end_year + 1):
        print("oisst:", open_data.fetch_oisst_year(cfg, year, method=args.oisst_method))


def _fetch(args):
    from picopast.ingest import earthdata

    cfg = load_config(args.config)
    paths = earthdata.fetch(cfg, args.product, args.start, args.end, args.period, limit=args.limit)
    print(f"{len(paths)} files in {paths[0].parent if paths else cfg.path('raw') / args.product}")


def _moana_check(args):
    from picopast.moana import atlantic_check

    report = atlantic_check.run(load_config(args.config), args.date, pc_mapping=args.pc_mapping)
    print(json.dumps(report, indent=2))


def _moana_run(args):
    from picopast.moana import box_run

    cfg = load_config(args.config)
    written, skipped = box_run.run(cfg, args.start, args.end, args.period, args.pc_mapping, args.refresh)
    print(f"{len(written)} MOANA maps in {cfg.path('interim') / 'moana' / args.pc_mapping / args.period}")
    if skipped:
        print(f"{len(skipped)} scenes skipped (no CMC SST yet): {skipped[0]} ...")


def _fallback_checks(args):
    from picopast import fallback_run

    out = fallback_run.report(load_config(args.config))
    print(out.read_text())


def _reconstruct(args):
    from picopast import reconstruct_run

    stages = ("table", "validate", "apply", "report") if args.stage == "all" else (args.stage,)
    out = reconstruct_run.run(load_config(args.config), stages=stages, refresh=args.refresh, sensor=args.sensor)
    print(out.read_text() if out.suffix == ".md" else f"wrote {out}")


def _chl_comparison(args):
    from picopast import fallback_run

    print(fallback_run.chlorophyll_comparison(load_config(args.config)).read_text())


def _sensor_comparison(args):
    from picopast import sensor_comparison

    print(sensor_comparison.report(load_config(args.config)).read_text())


def _record_check(args):
    from picopast import climate

    print(climate.check_sst_free(load_config(args.config)).read_text())


def _climate(args):
    from picopast import climate

    print(climate.report(load_config(args.config)).read_text())


def _route_d(args):
    from picopast import route_d

    cfg = load_config(args.config)
    if args.fetch:
        from picopast.ingest.route_d_inputs import fetch

        fetch(cfg)
    print(route_d.report(cfg, refresh=args.refresh).read_text())


def _check_e(args):
    from picopast import check_e

    print(check_e.report(load_config(args.config)).read_text())


def _virtual(args):
    from picopast import virtual

    print(virtual.main(workers=args.workers).read_text())


def _heatwave_end(args):
    from picopast import heatwave_end

    print(heatwave_end.main(refresh=args.refresh, n_boot=args.boot, n_boot_years=args.boot_years).read_text())


def _heatwave_depth(args):
    from picopast import heatwave_depth

    print(heatwave_depth.main(download_only=args.download_only, refresh=args.refresh, n_boot=args.boot,
                              workers=args.workers).read_text())


def _harmonise(args):
    from picopast import harmonise

    print(harmonise.main(refresh=args.refresh).read_text())


def _forecast(args):
    from picopast import forecast

    print(forecast.main().read_text())


def _shap(args):
    from picopast import shap_explain

    print(shap_explain.main().read_text())


def _headline(args):
    from picopast import headline

    print(headline.main().read_text())


def _serve(args):
    import os
    import subprocess
    import sys
    from pathlib import Path

    from picopast.explorer import coming_data, data, storm_data, zone_data

    path, storm_path, zone_path, coming_path = Path(args.data), Path(args.storm_data), Path(args.zone_data), Path("results/forecasts")
    if args.demo:
        path = data.synthetic(Path("data/products/explorer_demo"))
        storm_path = storm_data.synthetic(Path("data/products/storm_explorer_demo"))
        zone_path = zone_data.synthetic(Path("data/products/zone_explorer_demo"))
        coming_path = coming_data.synthetic(zone_path / "forecasts", zone_path)
    env = dict(os.environ, PICOPAST_EXPLORER_DATA=str(path.resolve()), PICOPAST_STORM_DATA=str(storm_path.resolve()),
               PICOPAST_ZONE_DATA=str(zone_path.resolve()), PICOPAST_FORECASTS=str(coming_path.resolve()))
    app = Path(data.__file__).with_name("home.py")
    cmd = [sys.executable, "-m", "streamlit", "run", str(app), "--server.port", str(args.port),
           "--server.headless", "true", "--browser.gatherUsageStats", "false",
           # the charts have black text: keep the page light on laptops set to dark mode
           "--theme.base", "light", "--theme.primaryColor", "#2a78d6", "--theme.textColor", "#000000",
           "--client.toolbarMode", "minimal"]
    print(f"PicoPast on http://localhost:{args.port} (data: {zone_path}, {storm_path}, {path})")
    subprocess.run(cmd, env=env, check=False)


def _zone_explorer_build(args):
    from pathlib import Path

    from picopast.explorer import zone_data

    print(zone_data.build(Path("data/products/zone_explorer")))


def _storm_explorer_build(args):
    from pathlib import Path

    from picopast.explorer import storm_data

    print(storm_data.build(Path("data/products/storm_explorer")))


def _explorer_build(args):
    from pathlib import Path

    from picopast.explorer import data

    print(data.build(Path("data/products/reconstruction/snpp/8D"), Path("data/interim/storms/storm_table.parquet"),
                     Path("data/interim/shap/results.json"), Path("data/products/explorer")))


def _final_test(args):
    from picopast import final_test

    print(final_test.main(build=args.build, n_boot=args.boot, power_reps=args.power_reps).read_text())


def _cyclone_heatwave(args):
    from picopast import storms_analysis

    print(storms_analysis.report(load_config(args.config), refresh=args.refresh,
                                 with_replication=args.replication).read_text())


def _route_d_reconstruct(args):
    from picopast import route_d_reconstruct

    print(route_d_reconstruct.report(load_config(args.config), refresh=args.refresh).read_text())


def _climate_maps(args):
    from picopast import climate_maps

    print(climate_maps.report(load_config(args.config)).read_text())


def _virtual_viirs_check(args):
    from picopast import virtual_viirs_run

    print(virtual_viirs_run.report(load_config(args.config)).read_text())


def _rq2(args):
    from picopast import rq2

    print(rq2.report(load_config(args.config)).read_text())


def _route_b(args):
    from picopast import route_b

    print(route_b.report(load_config(args.config)).read_text())


def _cloud_bias(args):
    from picopast import cloud_bias

    print(cloud_bias.main(args.boot))


def _stress_index(args):
    from picopast import stress

    print(stress.main(args.refresh))


def _stress_storms(args):
    from picopast import stress_storms

    print(stress_storms.main(args.boot))


def _stress_model(args):
    from picopast import stress_model

    print(stress_model.main(args.boot))


def _stress_audit(args):
    from picopast import stress_audit

    stress_audit.main()


def _habitat_compare(args):
    from picopast import habitat_compare, habitat_report

    if not args.report_only:
        habitat_compare.run(load_config(args.config))
    print(habitat_report.report_compare())


def _habitat_history(args):
    from picopast import habitat_history, habitat_report

    habitat_history.run(load_config(args.config))
    print(habitat_report.report_compare())


def _habitat_forecast(args):
    from picopast import habitat_forecast, habitat_report

    if not args.report_only:
        habitat_forecast.run(load_config(args.config))
    print(habitat_report.report_forecast())


def _forecast_now(args):
    from picopast import forecast_now, forecast_now_report

    cfg = load_config(args.config)
    if args.fetch:
        print(forecast_now.fetch(cfg), "NOAA-20 files since the study")
    if not args.report_only:
        forecast_now.run(cfg, args.new)
    print(forecast_now_report.report())


def _fetch_copernicus(args):
    """Runs in its own environment: copernicusmarine needs a newer boto3 than the NASA code."""
    import subprocess
    import sys
    from pathlib import Path

    python = Path(".venv-copernicus/bin/python")
    if not python.exists():
        sys.exit("First: python3 -m venv .venv-copernicus && .venv-copernicus/bin/pip install copernicusmarine, then "
                 "`.venv-copernicus/bin/copernicusmarine login` with your own free account.")
    script = Path(__file__).parent / "ingest" / "copernicus.py"
    root = load_config(args.config).path("raw") / "copernicus"
    sys.exit(subprocess.call([str(python), str(script), *args.items, "--root", str(root)]
                             + (["--dry-run"] if args.dry_run else [])))


def _copernicus_check(args):
    from picopast.ingest import copernicus_check

    print(copernicus_check.main())


def _story(args):
    from picopast import story

    for p in story.main():
        print(p)


def _review_docs(args):
    from picopast.review1 import build

    for p in build.main(capture=not args.no_screens):
        print(p)


def _carbon_test(args):
    from picopast.review1 import carbon

    print(carbon.main())


def _zone_hd(args):
    from picopast import zone_hd

    print(zone_hd.build(load_config(args.config), refresh=args.refresh))


def _zone_maps(args):
    from picopast import zone_maps

    res = json.loads(zone_maps.FACTS.read_text()) if args.report_only else zone_maps.run(load_config(args.config))
    print(zone_maps.report(res))


def _ship_checks(args):
    from picopast import ship_checks, ship_checks_report

    cfg = load_config(args.config)
    if args.fetch:
        for problem in ship_checks.fetch(cfg, args.workers):
            print("missing:", problem)
    if not args.report_only:
        ship_checks.run(cfg)
    print(ship_checks_report.report(cfg))


def _confusion(args):
    from picopast import confusion, confusion_report

    if not args.report_only:
        confusion.run(load_config(args.config))
    print(confusion_report.report(confusion_report.load()))


def _new_inputs(args):
    from picopast import accuracy_report, new_inputs

    cfg = load_config(args.config)
    if not args.report_only:
        for group in args.groups:
            new_inputs.run(cfg, group)
    print(accuracy_report.report_new_inputs(cfg))


def _second_record(args):
    from picopast import accuracy_report, second_record

    cfg = load_config(args.config)
    if not args.report_only:
        second_record.run(cfg, args.workers)
    print(accuracy_report.report_new_inputs(cfg))


def _other_seas(args):
    from picopast import accuracy_report, other_seas

    cfg = load_config(args.config)
    if not args.report_only:
        other_seas.scs_maps(args.workers)
        other_seas.run(cfg)
    print(accuracy_report.report_other_seas(cfg))


def _floats(args):
    from picopast import floats, floats_report

    cfg = load_config(args.config)
    if args.fetch:
        _tell(floats.fetch(cfg))
    if not args.report_only:
        floats.run(cfg)
    print(floats_report.write(cfg))


def _early_years(args):
    from picopast import early_years, early_years_report

    cfg = load_config(args.config)
    if args.fetch:
        _tell(early_years.fetch(cfg))
    if not args.report_only:
        early_years.run(cfg, args.workers)
    print(early_years_report.write(cfg))


def _other_products(args):
    from picopast import other_products, other_products_report

    cfg = load_config(args.config)
    if args.fetch:
        _tell(other_products.fetch(cfg))
    if not args.report_only:
        other_products.run(cfg)
    print(other_products_report.write(cfg))


def _data_sweep(args):
    from picopast import data_sweep

    print(data_sweep.write())


def _tell(failed: list[str]) -> None:
    """What a download could not get; the command goes on with what is there."""
    for line in failed:
        print("missing:", line)


def _model_settings(args):
    from picopast import accuracy_report, model_settings

    cfg = load_config(args.config)
    if not args.report_only:
        model_settings.run(cfg)
    print(accuracy_report.report_settings(cfg))


def _forecast_deep(args):
    from picopast import forecast_deep_report

    if not args.report_only:
        from picopast import forecast_deep

        forecast_deep.run(load_config(args.config))
    print(forecast_deep_report.report())


def _forecast_beside(args):
    from picopast import forecast_beside

    if not args.report_only:
        forecast_beside.run(load_config(args.config), args.new)
    print(forecast_beside.report())


def _moving_normal(args):
    from picopast import moving_normal, moving_normal_report

    if not args.report_only:
        moving_normal.run(load_config(args.config))
    print(moving_normal_report.write())


def _event_size(args):
    from picopast import event_size, event_size_report

    if not args.report_only:
        cfg = load_config(args.config)
        event_size.run(cfg)
        event_size.checks(cfg)
    print(event_size_report.write())


def _tipping(args):
    from picopast import tipping, tipping_report

    if not args.report_only:
        cfg = load_config(args.config)
        tipping.run(cfg)
        tipping.checks(cfg)
    print(tipping_report.write())


def _refuges(args):
    from picopast import refuges, refuges_report

    cfg = load_config(args.config)
    if not args.report_only:
        refuges.run(cfg)
        refuges.checks(cfg)
    print(refuges_report.write(cfg=cfg))


def _old_refuges(args):
    from picopast import old_refuges, old_refuges_report

    cfg = load_config(args.config)
    if not args.report_only:
        old_refuges.run(cfg)
        old_refuges.checks(cfg)
    print(old_refuges_report.write(cfg=cfg))


def _rescued(args):
    from picopast import rescued, rescued_report

    cfg = load_config(args.config)
    if not args.report_only:
        rescued.run(cfg)
        rescued.checks(cfg)
    print(rescued_report.write(cfg=cfg))


def _refuge_forecast(args):
    from picopast import refuge_forecast, refuge_forecast_report

    if not args.report_only:
        refuge_forecast.run(load_config(args.config))
    print(refuge_forecast_report.write())


def _bay_counts(args):
    from picopast import bay_counts, bay_counts_report

    if not args.report_only:
        bay_counts.run(load_config(args.config))
    print(bay_counts_report.write())


def _fresh_lid(args):
    from picopast import fresh_early, fresh_floats, fresh_lid, fresh_lid_report, fresh_why

    if not args.report_only:
        cfg = load_config(args.config)
        fresh_lid.run(cfg)
        fresh_lid.checks(cfg)
        fresh_floats.run(cfg)
        fresh_early.run(cfg)
        fresh_why.run(cfg)
    print(fresh_lid_report.write())


def _release(args):
    from picopast import release

    for k, v in release.build(load_config(args.config), fine=not args.without_fine).items():
        print(f"{k}: {v}")


def _second_program(args):
    from picopast import second_look

    if not args.report_only:
        second_look.run(rebuild=not args.keep_record)
    print(second_look.report())


def main(argv=None):
    p = argparse.ArgumentParser(prog="picopast", description=__doc__)
    p.add_argument("--config", default=None, help="path to picopast.yaml (default: config/)")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("login", help="store an Earthdata login in ~/.netrc").set_defaults(func=_login)

    c = sub.add_parser("check-access", help="list what NASA holds for a sample month")
    c.add_argument("--month", default="2025-01", help="YYYY-MM")
    c.set_defaults(func=_check_access)

    c = sub.add_parser("inventory", help="count ship measurements in open archives")
    c.add_argument("--skip-seabass", action="store_true", help="skip the slow SeaBASS listing")
    c.set_defaults(func=_inventory)

    c = sub.add_parser("fetch-open", help="download DMI, ONI and OISST (no login)")
    c.add_argument("--start-year", type=int, default=1991)
    c.add_argument("--end-year", type=int, default=date.today().year)
    c.add_argument("--oisst-method", default="opendap", choices=["opendap", "file"],
                   help="opendap: box only, rate-limited; file: 0.5 GB per year, then cut")
    c.set_defaults(func=_fetch_open)

    c = sub.add_parser("fetch", help="download a NASA product cut to the study box (needs login)")
    c.add_argument("product")
    c.add_argument("start", help="YYYY-MM-DD")
    c.add_argument("end", help="YYYY-MM-DD")
    c.add_argument("--period", default="DAY", choices=["DAY", "8D"])
    c.add_argument("--limit", type=int, default=None, help="at most this many files (for testing)")
    c.set_defaults(func=_fetch)

    c = sub.add_parser("moana-check", help="compare our MOANA with NASA's Atlantic L4 file")
    c.add_argument("date", help="YYYY-MM-DD")
    c.add_argument("--pc-mapping", default="operational", choices=["operational", "atbd"])
    c.set_defaults(func=_moana_check)

    c = sub.add_parser("moana-run", help="run MOANA on downloaded PACE box files")
    c.add_argument("start", help="YYYY-MM-DD")
    c.add_argument("end", help="YYYY-MM-DD")
    c.add_argument("--period", default="DAY", choices=["DAY", "8D"])
    c.add_argument("--pc-mapping", default="operational", choices=["operational", "atbd"])
    c.add_argument("--refresh", action="store_true", help="recompute existing maps")
    c.set_defaults(func=_moana_run)

    sub.add_parser(
        "fallback-checks", help="pre-registered fallback checks A, B and C"
    ).set_defaults(func=_fallback_checks)

    sub.add_parser(
        "chl-comparison", help="check C with a chlorophyll climatology in place of MOANA (descriptive)"
    ).set_defaults(func=_chl_comparison)

    sub.add_parser(
        "sensor-comparison", help="RQ4: SNPP vs NOAA-20 back-extensions (run reconstruct for both first)"
    ).set_defaults(func=_sensor_comparison)

    sub.add_parser(
        "virtual-viirs-check", help="PACE spectra through VIIRS band responses vs real same-day VIIRS"
    ).set_defaults(func=_virtual_viirs_check)

    sub.add_parser("route-b", help="Route B: rebuild a PACE spectrum from VIIRS bands, then MOANA").set_defaults(
        func=_route_b)

    sub.add_parser("rq2", help="RQ2: full PACE spectra vs virtual VIIRS bands, same models").set_defaults(func=_rq2)

    sub.add_parser("climate", help="RQ5: trends, IOD/ENSO lags, heatwave composites").set_defaults(func=_climate)
    sub.add_parser("record-check", help="score the picoeukaryote record without sea temperature on places and months it never saw"
                   ).set_defaults(func=_record_check)
    c = sub.add_parser("route-d", help="Route D: globally ship-trained, Indian-Ocean-adjusted model (check C)")
    c.add_argument("--refresh", action="store_true", help="recompute instead of using cached results")
    c.add_argument("--fetch", action="store_true", help="download the inputs first (OISST, WOA23, MODIS)")
    c.set_defaults(func=_route_d)
    c = sub.add_parser("route-d-reconstruct", help="back-extend Synechococcus and Prochlorococcus with Route D")
    c.add_argument("--refresh", action="store_true", help="rebuild the maps instead of using cached ones")
    c.set_defaults(func=_route_d_reconstruct)
    c = sub.add_parser("cyclone-heatwave", help="when cyclones hit heatwaves: storm table, tests and report")
    c.add_argument("--refresh", action="store_true", help="rebuild the storm table instead of using the cached one")
    c.add_argument("--replication", action="store_true", help="build the 2002-2011 MODIS-Aqua replication; once built, it stays in the report")
    c.set_defaults(func=_cyclone_heatwave)
    c = sub.add_parser("final-test", help="final confirmatory test over the whole Indian Ocean (pre-registered)")
    c.add_argument("--build", action="store_true", help="build the South Indian Ocean table and the T4 controls first")
    c.add_argument("--boot", type=int, default=5000, help="storm-resampling draws (pre-registered: 5000)")
    c.add_argument("--power-reps", type=int, default=500, help="power-simulation runs (pre-registered: 500)")
    c.set_defaults(func=_final_test)
    c = sub.add_parser("heatwave-end", help="storms end heatwaves, 1982-2026: ending rate, return, suppression")
    c.add_argument("--refresh", action="store_true", help="rebuild the counts and the point table")
    c.add_argument("--boot", type=int, default=5000, help="storm-resampling draws (pre-registered: 5000)")
    c.add_argument("--boot-years", type=int, default=2000, help="year-resampling draws for W1 (pre-registered: 2000)")
    c.set_defaults(func=_heatwave_end)
    c = sub.add_parser("heatwave-depth", help="heatwave depth from Argo floats: survival, bloom, cooling, mixing")
    c.add_argument("--refresh", action="store_true", help="rebuild the candidate and profile tables")
    c.add_argument("--download-only", action="store_true", help="only fetch the Argo profile files")
    c.add_argument("--boot", type=int, default=5000, help="storm-resampling draws (pre-registered: 5000)")
    c.add_argument("--workers", type=int, default=8, help="parallel downloads")
    c.set_defaults(func=_heatwave_depth)
    c = sub.add_parser("harmonise", help="WP1: map real VIIRS onto virtual bands, then the virtual-band model")
    c.add_argument("--refresh", action="store_true", help="rebuild the matched-pair table")
    c.set_defaults(func=_harmonise)
    sub.add_parser("forecast", help="WP3: gated 1-3 month forecast of the picoeukaryote index").set_defaults(
        func=_forecast)
    sub.add_parser("shap", help="WP2: SHAP explanations of Route A and Route D").set_defaults(func=_shap)
    sub.add_parser("headline", help="WP6: build results/headline_table.md from the score files").set_defaults(
        func=_headline)
    c = sub.add_parser("serve", help="WP5: run the PicoPast Explorer (local Streamlit app)")
    c.add_argument("--demo", action="store_true", help="use a small synthetic data set (no real data needed)")
    c.add_argument("--data", default="data/products/explorer", help="Explorer data folder")
    c.add_argument("--storm-data", default="data/products/storm_explorer", help="Storm Explorer data folder")
    c.add_argument("--zone-data", default="data/products/zone_explorer", help="Hospitable water data folder")
    c.add_argument("--port", type=int, default=8501)
    c.set_defaults(func=_serve)
    sub.add_parser("stress-audit", help="WP1: coverage of the five stress-index variables and storm points"
                   ).set_defaults(func=_stress_audit)
    c = sub.add_parser("habitat-compare", help="what heatwaves take from the hospitable zone and what cyclones give back "
                       "(pre-registered)")
    c.add_argument("--report-only", action="store_true", help="rebuild the report from the saved scores")
    c.set_defaults(func=_habitat_compare)
    sub.add_parser("habitat-history", help="reach of heatwaves and cyclones since 1982 (descriptive; needs heatwave-end)"
                   ).set_defaults(func=_habitat_history)
    c = sub.add_parser("habitat-forecast", help="forecast the hospitable zone 1-8 and 9-16 days ahead (pre-registered "
                       "gates)")
    c.add_argument("--report-only", action="store_true", help="rebuild the report from the saved scores")
    c.set_defaults(func=_habitat_forecast)

    c = sub.add_parser("forecast-now", help="forecast hospitable water for days that have not happened yet, from NOAA-20 (pre-registered)")
    c.add_argument("--fetch", action="store_true", help="first download NOAA-20's newest files (needs the Earthdata login)")
    c.add_argument("--new", action="store_true", help="also write down the next forecast; the background job does this every 8 days")
    c.add_argument("--report-only", action="store_true", help="only write the page again")
    c.set_defaults(func=_forecast_now)
    c = sub.add_parser("zone-hd", help="the hospitable zone at the satellite's own 4.6 km, 2012-2026 (about ten minutes)")
    c.add_argument("--refresh", action="store_true", help="build the file again")
    c.set_defaults(func=_zone_hd)
    c = sub.add_parser("zone-maps", help="high-definition maps of the hospitable zone (events picked by rule)")
    c.add_argument("--report-only", action="store_true", help="rewrite the report from the saved numbers")
    c.set_defaults(func=_zone_maps)
    c = sub.add_parser("ship-checks", help="the ship counts of 2015-2026 against the record, the daily PACE maps and, in the Pacific, the colour rule")
    c.add_argument("--fetch", action="store_true", help="first download the counts and the satellite windows along the cruises outside our box")
    c.add_argument("--workers", type=int, default=2, help="downloads at the same time")
    c.add_argument("--report-only", action="store_true", help="rewrite the report from the saved results")
    c.set_defaults(func=_ship_checks)
    c = sub.add_parser("confusion", help="confusion matrices for every yes-or-no result in the project")
    c.add_argument("--report-only", action="store_true", help="redraw from the saved counts")
    c.set_defaults(func=_confusion)
    c = sub.add_parser("new-inputs", help="would a second satellite or the pixels next door bring the index closer to PACE? (pre-registered)")
    c.add_argument("--groups", nargs="+", default=["peuk"], choices=["peuk", "syn", "pro"], help="the other two groups are information only")
    c.add_argument("--report-only", action="store_true", help="rewrite the report from the saved scores")
    c.set_defaults(func=_new_inputs)
    c = sub.add_parser("second-record", help="a full second record with more satellites: is it steady, and do the story's tests hold on it? "
                       "(pre-registered; about two minutes per year, goes on where it stopped)")
    c.add_argument("--workers", type=int, default=2, help="years at the same time")
    c.add_argument("--report-only", action="store_true", help="rewrite the page of new-inputs from the saved results")
    c.set_defaults(func=_second_record)
    c = sub.add_parser("other-seas", help="does the index work in the South China Sea, and does one sea teach another? (pre-registered)")
    c.add_argument("--workers", type=int, default=2, help="parallel processes for the MOANA maps")
    c.add_argument("--report-only", action="store_true", help="rewrite the report from the saved scores")
    c.set_defaults(func=_other_seas)
    c = sub.add_parser("floats", help="do floats in the water see the story's two steps? 104 BGC-Argo floats, 2011-2026 (pre-registered)")
    c.add_argument("--fetch", action="store_true", help="first download the float files (about 510 MB, no login)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_floats)
    c = sub.add_parser("early-years", help="the story in 1997-2011, years the index has never seen, and the older ship counts in their own week "
                       "(pre-registered; about half an hour, goes on where it stopped)")
    c.add_argument("--fetch", action="store_true", help="first download OC-CCI's colours for 1997 to 2011 (about 5 GB, no login)")
    c.add_argument("--workers", type=int, default=3, help="years at the same time")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_early_years)
    c = sub.add_parser("other-products", help="other teams' maps beside ours: Copernicus' plankton groups at the ship stations, NOAA's heatwaves in the story "
                       "(pre-registered)")
    c.add_argument("--fetch", action="store_true", help="first download NOAA's maps and the Copernicus windows (needs a Copernicus Marine login)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_other_products)
    sub.add_parser("data-sweep", help="write the page about the archives asked for more data, from results/data_sweep").set_defaults(func=_data_sweep)
    c = sub.add_parser("model-settings", help="compare the settings of the record's and the forecast's models (pre-registered; about an hour)")
    c.add_argument("--report-only", action="store_true", help="rewrite the report from the saved scores")
    c.set_defaults(func=_model_settings)
    c = sub.add_parser("forecast-deep", help="compare five networks that see the whole map with the published forecast (pre-registered; hours; needs the `deep` extra)")
    c.add_argument("--report-only", action="store_true", help="rewrite the report from the saved scores")
    c.set_defaults(func=_forecast_deep)
    c = sub.add_parser("forecast-beside", help="the deep network's live forecast beside the published one: one check with NOAA-20, then the scores (pre-registered; needs the `deep` extra)")
    c.add_argument("--new", action="store_true", help="also write down the network's next forecast; the background job does this every 8 days")
    c.add_argument("--report-only", action="store_true", help="only write the page again")
    c.set_defaults(func=_forecast_beside)
    c = sub.add_parser("moving-normal", help="the story's tests with heatwaves counted without the warming trend, and against the 30 years before each year (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_moving_normal)
    c = sub.add_parser("event-size", help="does the size of a heatwave or a cyclone matter for hospitable water? (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_event_size)
    c = sub.add_parser("bay-counts", help="ship counts of the Bay of Bengal, 2018 and 2015, against the index (rule written first; the file is fetched by hand)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_bay_counts)
    c = sub.add_parser("fresh-lid", help="does the fresh surface layer of the Bay of Bengal change what heatwaves take and cyclones give? (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_fresh_lid)
    c = sub.add_parser("tipping", help="do heatwaves tip hospitable water over or hold poor water down, and do cyclones rescue or protect? (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_tipping)
    c = sub.add_parser("refuges", help="places that keep their hospitable water in heatwaves: a map of 2012-2019 tested on 2020-2026 (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_refuges)
    c = sub.add_parser("old-refuges", help="were the refuges there in 1997-2011, and do they give less shelter now? After refuges and early-years (rule written first)")
    c.add_argument("--report-only", action="store_true")
    c.set_defaults(func=_old_refuges)
    c = sub.add_parser("rescued", help="do different cyclones do the same at the same place, and do refuges gain less? After refuges (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_rescued)
    c = sub.add_parser("refuge-forecast", help="does the refuge map help the forecast? After rescued and habitat-forecast; about two minutes (rule written first)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.set_defaults(func=_refuge_forecast)
    c = sub.add_parser("second-program", help="the headline numbers again, by programs that share no code with this one (about twelve minutes)")
    c.add_argument("--report-only", action="store_true", help="rewrite the page from the saved results")
    c.add_argument("--keep-record", action="store_true", help="do not build the index record again from the raw files (saves eight minutes)")
    c.set_defaults(func=_second_program)
    c = sub.add_parser("release", help="the index, hospitable water, heatwaves and cyclones as files for an archive such as Zenodo, checked against the published numbers (publishes nothing)")
    c.add_argument("--without-fine", action="store_true", help="leave out the 4.6 km file (300 MB)")
    c.set_defaults(func=_release)
    c = sub.add_parser("fetch-copernicus", help="download the ARMOR3D water column (needs a Copernicus Marine login)")
    c.add_argument("items", nargs="*", default=["armor3d_mld", "armor3d_t100", "armor3d_sss"])
    c.add_argument("--dry-run", action="store_true", help="list the files only")
    c.set_defaults(func=_fetch_copernicus)
    sub.add_parser("copernicus-check", help="check the Copernicus fields against Argo floats and WOA23"
                   ).set_defaults(func=_copernicus_check)
    sub.add_parser("story", help="write docs/storyline.md and the README's story from the result files; fails if a result "
                   "no longer supports it").set_defaults(func=_story)
    c = sub.add_parser("review-docs", help="WP9: build the Review I documents into docs/review1/")
    c.add_argument("--no-screens", action="store_true", help="skip the Explorer screenshots")
    c.set_defaults(func=_review_docs)
    sub.add_parser("carbon-test", help="log one CodeCarbon test run (provisional until the team confirms the tool)"
                   ).set_defaults(func=_carbon_test)
    sub.add_parser("zone-explorer-build", help="build the data of the Hospitable water view from the zone forecast and "
                   "the story").set_defaults(func=_zone_explorer_build)
    sub.add_parser("storm-explorer-build", help="WP8: build the Storm Explorer data from the WP2-WP4 outputs"
                   ).set_defaults(func=_storm_explorer_build)
    sub.add_parser("explorer-build", help="WP5: condense the back-extension into the Explorer data file"
                   ).set_defaults(func=_explorer_build)
    c = sub.add_parser("virtual", help="virtual experiments: each storm run with and without its heatwave (1-D model)")
    c.add_argument("--workers", type=int, default=6, help="parallel processes")
    c.set_defaults(func=_virtual)
    c = sub.add_parser("cloud-bias", help="WP5.1: cloud selection bias in post-storm chlorophyll (pre-registered)")
    c.add_argument("--boot", type=int, default=2000, help="storm-resampling draws (pre-registered: 2000)")
    c.set_defaults(func=_cloud_bias)
    c = sub.add_parser("stress-index", help="WP2: ecosystem energy stress index, thresholds and regimes")
    c.add_argument("--refresh", action="store_true", help="rebuild the 0.25 degree cube")
    c.set_defaults(func=_stress_index)
    c = sub.add_parser("stress-storms", help="WP3: storms, heatwaves and the stress index (pre-registered)")
    c.add_argument("--boot", type=int, default=2000, help="storm-resampling draws (pre-registered: 2000)")
    c.set_defaults(func=_stress_storms)
    c = sub.add_parser("stress-model", help="WP4: predict the post-storm squeeze (pre-registered gate)")
    c.add_argument("--boot", type=int, default=2000, help="storm-resampling draws (pre-registered: 2000)")
    c.set_defaults(func=_stress_model)
    sub.add_parser("check-e", help="check E: new HPLC stations vs the Route D record (pre-registered)").set_defaults(
        func=_check_e)
    sub.add_parser("climate-maps", help="RQ5 per 0.25° cell: ENSO, IOD and heatwave composite maps").set_defaults(
        func=_climate_maps)

    c = sub.add_parser("reconstruct", help="back-extend MOANA to 2012 from VIIRS (all groups, tiered)")
    c.add_argument("--stage", default="all", choices=["all", "table", "validate", "apply", "report"])
    c.add_argument("--sensor", default=None, choices=["snpp", "noaa20"], help="default: config reconstruction.sensor")
    c.add_argument("--refresh", action="store_true", help="redo cached stages")
    c.set_defaults(func=_reconstruct)

    args = p.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
