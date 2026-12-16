"""Operator-approved offline scoring. API users cannot specify images or commands."""
import json
import os
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, conint

from scoring_artifacts import digest
from validator_sandbox import ApprovedImage


class ObservationInput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    miner:int=Field(ge=0,le=65535)
    expected_query:str=Field(max_length=256)
    answered_query:str=Field(max_length=256)
    quality:int=Field(ge=0,le=100)
    submitted_metric:int=Field(ge=-1000,le=1000)


class ScoreOutput(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    scores:list[conint(strict=True,ge=0,le=100)]=Field(min_length=1,max_length=256)


class ArtifactManifest(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    name:str=Field(pattern=r'^[a-zA-Z0-9_.-]{1,64}$')
    version:str=Field(pattern=r'^[a-zA-Z0-9_.-]{1,64}$')
    image:str
    source_sha256:str=Field(pattern=r'^[0-9a-f]{64}$')
    contract:str='bounded-score/v1'
    provenance:str=Field(min_length=1,max_length=400)

    def image_reference(self):
        return ApprovedImage(self.image,self.source_sha256,self.contract)


def catalog():
    path=os.getenv('TAOFORGE_VALIDATOR_REGISTRY','')
    if not path: return []
    with Path(path).open('rb') as handle:
        raw=handle.read(1024*1024+1)
    if len(raw)>1024*1024: raise ValueError('Operator registry exceeds limit')
    entries=[]; identities=set()
    items=json.loads(raw)
    if not isinstance(items,list): raise ValueError('Invalid operator registry')
    for item in items:
        manifest=ArtifactManifest.model_validate(item)
        manifest.image_reference()
        identity=(manifest.name,manifest.version)
        if identity in identities: raise ValueError('Duplicate validator version')
        identities.add(identity)
        entries.append({'manifest':manifest.model_dump(),'sha256':digest(manifest.model_dump()),
                        'execution':'operator worker required',
                        'input_schema':ObservationInput.model_json_schema(),
                        'output_schema':ScoreOutput.model_json_schema()})
    return entries
