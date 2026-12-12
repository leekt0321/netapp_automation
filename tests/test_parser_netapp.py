from app.parser_netapp import decode_text_content, parse_netapp_log


def test_parse_single_cluster_summary_fields(sample_log: str):
    summary = parse_netapp_log(sample_log)

    assert summary["vendor"] == "NetApp"
    assert summary["hostname"] == "FAS2750"
    assert summary["model_name"] == "FAS2750"
    assert summary["ontap_version"] == "9.17.1P2"
    assert summary["controller_serial"] == "952047001063,952047000902"


def test_parse_12_node_cluster_models_and_serials(sample_12_node_log: str):
    summary = parse_netapp_log(sample_12_node_log)

    assert summary["hostname"] == "cloudv4"
    assert summary["model_name"] == "FAS8300,AFF-A400"
    assert "952237000136" in summary["controller_serial"]
    assert "952344003865" in summary["controller_serial"]


def test_decode_text_content_handles_utf16_le_without_bom():
    content = "rnasop01::> system health alert show\nNode: A220-DR-01\n".encode("utf-16-le")

    decoded = decode_text_content(content)

    assert decoded == "rnasop01::> system health alert show\nNode: A220-DR-01\n"
    assert "\x00" not in decoded


def test_parse_log_accepts_admin_and_regular_prompts():
    regular_prompt_summary = parse_netapp_log("rnasop01::> node show\nNetApp Release 9.17.1P2\n")
    admin_prompt_summary = parse_netapp_log("rnasop01::*> node show\nNetApp Release 9.17.1P2\n")

    assert regular_prompt_summary["hostname"] == "rnasop01"
    assert admin_prompt_summary["hostname"] == "rnasop01"


def test_build_section_contents_matches_individual_extractors():
    from app import parser_netapp as parser

    text = (
        "garbage line\n"
        "c1::*> disk show -broken\r\n"
        "\n"
        "1.0.1  broken\n"
        "c1::*> DISK SHOW\n"
        "1.0.0  1TB\n"
        "c1::*> snapmirror show-history\n"
        "This table is currently empty.\n"
        "c1::*> event log show -severity ERROR\n"
        "4/1/2026 10:00:00 c1-01 ERROR  a.b: message\n"
        "c1::*> disk show\n"
        "1.0.0  1TB\n"
    )
    contents = parser.build_section_contents(text)
    assert contents["Disk"] == parser.extract_disk_section_text(text)
    assert contents["Snapmirror"] == parser.extract_snapmirror_section_text(text)
    assert contents["Event log"] == parser.extract_event_log_section_contents(text)
    assert "1.0.1  broken" in contents["Disk"]
    assert set(contents) == set(parser.LOG_SECTION_NAMES)


def test_volume_count_ignores_entries_footer():
    from app.parser_netapp import extract_volume_count

    text = (
        "c1::> vol show\n"
        "Vserver   Volume       Aggregate    State      Type       Size  Available Used%\n"
        "--------- ------------ ------------ ---------- ---- ---------- ---------- -----\n"
        "svm1      vol1         aggr1        online     RW        100GB      50GB   50%\n"
        "svm1      vol2         aggr1        online     RW        100GB      50GB   50%\n"
        "svm1      svm1_root    aggr1        online     RW          1GB       1GB    5%\n"
        "3 entries were displayed.\n"
        "4/1/2026 10:00:00 c1-01 ERROR  wafl.vol.full: x\n"
    )
    assert extract_volume_count(text) == 2
