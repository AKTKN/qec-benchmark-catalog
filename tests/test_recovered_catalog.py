"""Inventory, source bytes, and resolution regressions (no Stim or network)."""
from collections import Counter
import hashlib
import pytest
from qec_benchmark_catalog import Catalog, __version__
from qec_benchmark_catalog.artifacts import verify_source_bytes, obtain_artifact
from qec_benchmark_catalog.errors import ParameterError, IntegrityError, OfflineError


def test_inventory():
    c = Catalog.open(offline=True)
    assert __version__ == '0.0.1'
    assert len(c.snapshot()['sources']) == 19
    assert Counter(r.kind for r in c.search(include_reference=True)) == {'generator':35,'artifact':56,'reference':2}
    assert sum(len(r.get('artifacts',[])) for r in c.snapshot()['recipes']) == 130
    assert len(c.paper_data()) == 15


def test_legacy_snapshot():
    c = Catalog.open('tier-s-0.0.0', offline=True)
    assert c.snapshot()['schema_version'] == '0.1.0'
    assert len(c.search(include_reference=True)) == 25


@pytest.mark.parametrize('name',['quits-hgp-225','quits-hgp-225-depth12','quits-lp-544','lee-bicycle-102-z','malcolm-shyps-49','bhardwaj-mitten-150-x','bhardwaj-mitten-150-dem','mitten-dist-m4ri-150-x','mitten-quits-150-custom','mitten-structured-600-d14-z'])
def test_preset_default(name):
    c = Catalog.open(offline=True)
    r = c.resolve(name)
    assert r.parameters == {'p':.001}
    with pytest.raises(ParameterError):
        c.resolve(name,rounds=7)


def test_distinct_schedule_ids():
    c=Catalog.open(offline=True)
    a,b=c.resolve('quits-hgp-225'),c.resolve('quits-hgp-225-depth12')
    assert a.request_id != b.request_id
    assert a.recipe['provider_config']['expected_two_qubit_depth'] == 8
    assert b.recipe['provider_config']['expected_two_qubit_depth'] == 12


def test_all_bundled_source_bytes():
    c = Catalog.open(offline=True)
    unique = {}
    for r in c.snapshot()['recipes']:
        for a in [*r.get('artifacts',[]),*r.get('provider_config',{}).get('inputs',{}).values()]:
            unique[a['id']]=a
    for a in c.paper_data():
        unique[a['id']]=a
    count=0
    for a in unique.values():
        if a.get('bundled_path'):
            verify_source_bytes((c.data_root/a['bundled_path']).read_bytes(),a)
            count+=1
    assert count == 73


def test_fixed_parameter_constraints():
    c=Catalog.open(offline=True)
    with pytest.raises(ParameterError):
        c.resolve('lee-bicycle-102-z',p=.002)
    assert c.resolve('bhardwaj-mitten-150-dem').artifact['format'] == 'dem'


def test_paper_data(tmp_path):
    c=Catalog.open(offline=True,cache_dir=tmp_path/'cache')
    records=c.paper_data(source='malcolm-shyps')
    assert len(records)==12
    for a in records:
        raw=c.fetch_paper_data(a['id'])
        verify_source_bytes(raw,a)
        path=c.fetch_paper_data(a['id'],tmp_path/a['id'].split('/')[-1])
        assert path.read_bytes()==raw


def test_git_digest(tmp_path):
    raw=b'fixed input\n'
    a={'id':'test','size_bytes':len(raw),'format':'matrix','source_blob_sha1':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),'locator':{'url':'https://example.invalid/matrix'}}
    verify_source_bytes(raw,a)
    with pytest.raises(IntegrityError):
        verify_source_bytes(raw+b'bad',a)
    with pytest.raises(OfflineError):
        obtain_artifact(a,data_root=tmp_path,cache_dir=tmp_path/'cache',offline=True)


def test_pinned_provider_inputs_are_offline(tmp_path):
    c=Catalog.open(offline=True,cache_dir=tmp_path/'cache')
    a=c.prefetch(recipe_id='quits-hgp-225')
    assert len(a)==1 and a[0]['origin']=='bundled'
    with pytest.raises(OfflineError):
        c.prefetch(recipe_id='bhardwaj-mitten-150-x')


def test_no_missing_or_ambiguous_preset_parameters():
    c=Catalog.open(offline=True)
    for r in c.snapshot()['recipes']:
        if r['source_id'] in {'quits','bicycle-race','malcolm-shyps','yarn','dist-m4ri-yarn','dist-m4ri-quits','dist-m4ri-structured'}:
            assert set(r['parameter_schema']['properties']) == {'p'}
            assert c.resolve(r['id']).parameters=={'p':.001}
            if r['kind']=='artifact':
                for a in c.available(r['id']):
                    assert c.resolve(r['id'],**a).artifact is not None
