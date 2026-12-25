
using System;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;

public class PenguinExamination : MonoBehaviour
{
    [SerializeField] private InputActionReference _interactAct;
    [SerializeField] private PhoneDialogue _dialogueSystem;
    [SerializeField] private GameObject _questPanel;
    [SerializeField] private GameObject _signPointer;
    [SerializeField] private TextMeshProUGUI _penguinAmout;
    [SerializeField] private float _searchRadius = 2f;
    [SerializeField] private int _maxPenguinAmout = 5;

    private Vector3 _currentPenguinPos;
    private GameObject _penguinObj;
    private int _examinatedPenguins = 0;

    public event Action NeedFind;
    public event Action AllPenguinsWasCollected;

    private void OnEnable()
    {
        _interactAct.action.Enable();
        _interactAct.action.performed += Collect;
        _dialogueSystem.StartQuest += PanelEnable;
    }

    private void OnDisable()
    {
        _interactAct.action.Disable();
        _interactAct.action.performed -= Collect;
        _dialogueSystem.StartQuest -= PanelEnable;
    }

    private void OnTriggerEnter(Collider other)
    {
        if (other.CompareTag("Penguin"))
        {
            _currentPenguinPos = other.transform.position;
            _penguinObj = other.gameObject;
        }
    }

    private void PanelEnable()
    {
        _questPanel.SetActive(true);
        _signPointer.SetActive(true);

        NeedFind?.Invoke();
        UpdateUI();
    }

    private void Collect(InputAction.CallbackContext context)
    {
        if(Vector3.Distance(transform.position, _currentPenguinPos) <= _searchRadius)
        {
            _examinatedPenguins++;
            

            if (_examinatedPenguins >= _maxPenguinAmout)
            {
                _questPanel.SetActive(false);
                _signPointer.SetActive(false);

                AllPenguinsWasCollected?.Invoke();
            }

            UpdateUI();
            _penguinObj.tag = "Untagged";
            _penguinObj.SetActive(false);
            Destroy(_penguinObj.gameObject);

            NeedFind?.Invoke();
        }
    }

    private void UpdateUI()
    {
        _penguinAmout.text = _examinatedPenguins.ToString();
    }
}
