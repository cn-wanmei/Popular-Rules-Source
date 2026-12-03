from scripts.source_collection_registration import canonical_service_id,required_collection_services

def test_only_enabled_verified_and_production_services_are_required():
    state={"review":{"state":"review","enabled":True},"canary":{"state":"canary","enabled":True},"disabled":{"state":"production","enabled":False},"verified":{"state":"verified","enabled":True},"production":{"state":"production","enabled":True}}
    assert required_collection_services(state,state)==["production","verified"]

def test_canonical_service_id_matches_existing_normalization():
    assert canonical_service_id("  Huawei-Cloud API  ")=="huaweicloudapi"
