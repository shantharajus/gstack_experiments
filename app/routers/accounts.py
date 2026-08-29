from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import AccountCreate, AccountResponse, AccountUpdate

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.post("", response_model=AccountResponse, status_code=201)
def create_account(data: AccountCreate, db: Session = Depends(get_db)):
    return crud.create_account(db, data)


@router.get("/{account_number}", response_model=AccountResponse)
def get_account(account_number: str, db: Session = Depends(get_db)):
    account = crud.get_account(db, account_number)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_number} not found")
    return account


@router.patch("/{account_number}", response_model=AccountResponse)
def update_account(
    account_number: str, data: AccountUpdate, db: Session = Depends(get_db)
):
    account = crud.update_account(db, account_number, data)
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_number} not found")
    return account


@router.delete("/{account_number}", status_code=204)
def delete_account(account_number: str, db: Session = Depends(get_db)):
    deleted = crud.delete_account(db, account_number)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Account {account_number} not found")
