"""Create the top-level manifest.json from build + verification reports."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

EXTRA = {
    "station": {
        "description_ru": "Наружный комплекс антарктической станции «Восток-6»: приподнятый корпус на стальных опорах, обшивка с тёплыми окнами, открытый дверной проём с рамой и тёмным тамбуром, входной трап с навесом, дизель-генераторный блок, радиорубка, антенна-тарелка, решётчатая мачта с Яги, вентиляция, громкоговоритель, лестница, сосульки и снежные заносы. Дверное полотно, ручка и петли вынесены в отдельный FBX 07.",
        "reference": "Оригинальный дизайн по мотивам советской станции «Восток»; вымышленное обозначение «Восток-6».",
        "scope": "Только экстерьер и снежный диорамный подиум; внутренние помещения не входят. Дверь съёмная (FBX 07); проём за ней — тёмная живописная ниша, не проходимый интерьер.",
        "origin": "Центр подошвы снежного подиума на уровне его верхней плоскости (Z=0).",
        "previews": ["Previews/00_overview.png", "Previews/01_station_vostok6.png", "Previews/08_station_rear.png", "Previews/10_station_door_open.png"],
    },
    "table": {
        "description_ru": "Лабораторный стол «СТОЛ-04» на стальном каркасе: светлый ламинированный верх с кольцами от кружек и выцветшими следами, три ящика справа, металлические ручки, задняя панель, бирка инвентаря.",
        "reference": "Собирательный образ советской лабораторной/полевой мебели 1980-х.",
        "scope": "Отдельный предмет мебели; без предметов на столешнице.",
        "origin": "Центр проекции корпуса на пол (Z=0); передняя сторона — −Y.",
        "previews": ["Previews/02_table_lab.png", "Previews/07_furniture_set.png"],
    },
    "chair": {
        "description_ru": "Стул «ИК-12» на трубчатом стальном каркасе: потёртое зелёное виниловое сиденье и спинка, разрыв обивки с загнутым клапаном на передней части сиденья, трафаретный номер, болты и резиновые наконечники.",
        "reference": "Собирательный образ советского учрежденческого стула.",
        "scope": "Отдельный предмет мебели; статичный, без анимации.",
        "origin": "Центр проекции на пол (Z=0); передняя сторона — −Y.",
        "previews": ["Previews/03_chair_tube.png", "Previews/07_furniture_set.png"],
    },
    "bed": {
        "description_ru": "Односпальная железная койка «К-07»: крашеный трубчатый каркас с шишечками, пружинящие рейки, полосатый матрас, подушка, смятая простыня, шерстяное одеяло в полоску с подогнутым краем и тканевой биркой.",
        "reference": "Собирательный образ советской больничной/барачной койки.",
        "scope": "Статичная low-poly геометрия ткани (без симуляции одеяла); койка целиком.",
        "origin": "Центр проекции каркаса на пол (Z=0); изголовье направлено в +Y, стоп-край к зрителю (−Y).",
        "previews": ["Previews/04_bed_cot.png", "Previews/07_furniture_set.png"],
    },
    "phone": {
        "description_ru": "Настольный телефон с вращающимся диском в духе советского ТА-68: кремовый бакелитовый корпус, тёмная трубка, 10 пальцевых отверстий с цифрами, металлический ограничитель, красная кнопка, номерная карточка «01» и витой шнур из геометрии (13 витков).",
        "reference": "Оригинальная стилизация под советский дисковый телефон; обозначение «ТА-68 / В-6» декоративное.",
        "scope": "Один статичный мешок: диск и трубка не вынесены в отдельные объекты; без анимации.",
        "origin": "Центр основания (Z=0); передняя сторона — −Y. Шнур выходит влево до X≈−0.19 м.",
        "previews": ["Previews/05_telephone_rotary.png", "Previews/07_furniture_set.png"],
        "suggested_nightstand_offset_m": [0.0, 0.0, 0.623],
    },
    "nightstand": {
        "description_ru": "Тумбочка «Т-19»: оливковый ламинат с потёртостями, выдвижной ящик с металлической ручкой, приоткрытая на 12.6° дверца на петлях, внутренние полки, эмалированная кружка и сложенное бельё, боковой поручень-полотенцедержатель, инвентарный ярлык.",
        "reference": "Собирательный образ советской больничной/барачной тумбочки.",
        "scope": "Отдельный предмет мебели. Верхняя плоскость свободна под телефон; габарит по глубине указан с учётом приоткрытой дверцы и поручня.",
        "origin": "Центр проекции корпуса на пол (Z=0); передняя сторона — −Y. Верхняя плоскость: Z=0.623 м, 0.54 × 0.456 м.",
        "previews": ["Previews/06_nightstand_t19.png", "Previews/07_furniture_set.png"],
    },
    "door": {
        "description_ru": "Съёмное стальное дверное полотно главного входа станции: наружная оранжевая сторона с окном, табличкой «ВХОД» и рычажной ручкой; внутренняя сторона с холодным окном, трафаретом «ВЫХОД» и круглой ручкой-кнопкой; три петли на оси origin, заклёпки, потёртости и ржавчина.",
        "reference": "Оригинальная дверь для станции «Восток-6»; продолжение стиля входной группы станции.",
        "scope": "Отдельный статичный меш. Готов к вращению вокруг вертикальной оси, проходящей через origin (ось петель). Без встроенной анимации и скриптов.",
        "origin": "Ось петель у нижней кромки полотна (X=0, Y=0, Z=0). Полотно занимает X=0…1.25 м, Z=0…2.06 м; наружная сторона смотрит в −Y.",
        "hinge_control": {
            "axis_blender": "Z (локальная вертикальная ось через origin)",
            "axis_fbx_y_up": "Y",
            "rotation_degrees_range": [-120, 0],
            "closed_angle_deg": 0.0,
            "open_angle_deg_suggested": -65.0,
            "opening_direction": "Отрицательный угол вокруг локальной вертикальной оси открывает полотно наружу (перед станцией).",
            "station_hinge_position_blender_m": [3.175, -4.151, 2.22],
            "leaf_size_m": [1.25, 0.075, 2.06],
            "fit_note": "При закрытой двери (угол 0°) полотно встаёт в проём станции без зазоров; при −66° край проходит над площадкой перед трапом.",
        },
        "previews": ["Previews/09_door_station.png", "Previews/10_station_door_open.png", "Previews/00_overview.png"],
    },
}


def main():
    build = json.loads((HERE / "build_report.json").read_text(encoding="utf-8"))
    verify = json.loads((HERE / "verification_report.json").read_text(encoding="utf-8"))
    vmap = {r["key"]: r for r in verify["results"]}
    assets = []
    for b in build:
        k = b["key"]
        v = vmap[k]
        item = {
            "key": k,
            "title": b["title"],
            "fbx": b["file"],
            "object": b["object"],
            "triangles": b["triangles"],
            "vertices": b["vertices"],
            "dimensions_m": b["dimensions_m"],
            "bounds_min_m": b["bounds_min"],
            "bounds_max_m": b["bounds_max"],
            "material_count": b["materials"],
            "uv_layers": b["uv_layers"],
            "atlas": {
                "file": "Textures/" + b["texture"],
                "size_px": b["texture_px"],
                "embedded_in_fbx": v["reimported"]["image_embedded"],
                "filter_recommended": "Point / Nearest",
                "color_space": "sRGB",
                "pbr": False,
            },
            "fbx_bytes": b["fbx_bytes"],
            "fbx_sha256": v["sha256"],
            "rigged": False,
            "animated": False,
            "verified_roundtrip": v["passed"],
        }
        item.update(EXTRA[k])
        assets.append(item)
    manifest = {
        "pack": "Антарктический комплект «Восток-6» / PS1 Horror Assets",
        "version": "1.1",
        "language": "ru",
        "style": ["PS1", "low-poly", "single low-res atlas per asset", "nearest/point sampling", "15-bit inspired previews"],
        "units": "metres (1 unit = 1 m)",
        "coordinate_system": {
            "blender": {"up": "+Z", "front": "-Y", "origin": "footprint centre on floor / snow top; door origin = hinge axis at leaf bottom"},
            "fbx_export": {"format": "FBX 7.4 binary", "up": "+Y", "forward": "-Z", "unit_scale_option": "FBX_SCALE_UNITS"},
        },
        "totals": {
            "models": len(assets),
            "triangles": sum(a["triangles"] for a in assets),
            "vertices": sum(a["vertices"] for a in assets),
            "fbx_bytes": sum(a["fbx_bytes"] for a in assets),
            "unique_atlases": len(assets),
        },
        "recommended_import": {
            "unity": {"texture_filter": "Point (no filter)", "aniso": 0, "mipmaps": "off or very low", "sRGB": True, "generate_colliders": False, "animation_type": "None", "scale_factor": 1.0},
            "godot": {"texture_filter": "Nearest", "mipmaps": "off", "fbx_scale": 1.0},
            "unreal": {"texture_filter": "Nearest", "mip_gen": "NoMipmaps", "import_uniform_scale": 1.0, "import_materials": True},
        },
        "previews": [
            {"file": "Previews/00_overview.png", "title": "Обзор всего комплекта"},
            {"file": "Previews/00_props_overview.png", "title": "Обзор пяти предметов"},
            {"file": "Previews/01_station_vostok6.png", "title": "Станция «Восток-6» — главный ракурс"},
            {"file": "Previews/02_table_lab.png", "title": "Стол «СТОЛ-04»"},
            {"file": "Previews/03_chair_tube.png", "title": "Стул «ИК-12»"},
            {"file": "Previews/04_bed_cot.png", "title": "Койка «К-07»"},
            {"file": "Previews/05_telephone_rotary.png", "title": "Телефон «ТА-68 / В-6»"},
            {"file": "Previews/06_nightstand_t19.png", "title": "Тумбочка «Т-19»"},
            {"file": "Previews/07_furniture_set.png", "title": "Комплект мебели в сборе"},
            {"file": "Previews/08_station_rear.png", "title": "Станция — вид с тыла"},
            {"file": "Previews/09_door_station.png", "title": "Дверь станции — отдельный FBX (origin на петлях)"},
            {"file": "Previews/10_station_door_open.png", "title": "Станция и дверь в сборе: дверь повёрнута на −66° вокруг оси петель"},
        ],
        "verification": {
            "all_passed": verify["all_passed"],
            "tool": "Blender " + verify["blender_version"],
            "method": "Round-trip import of every final FBX into a factory-clean scene; counts, dimensions, transforms, UVs, embedded texture and topology checked.",
        },
        "assets": assets,
    }
    path = ROOT / "manifest.json"
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[manifest] {path}: {len(assets)} assets, {manifest['totals']['triangles']} triangles, {manifest['totals']['fbx_bytes']} bytes")


if __name__ == "__main__":
    main()
